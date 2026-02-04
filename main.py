import pygame, sys, random

class LevelParser:
    def __init__(self, fpath):
        self.level_map = {}
        self.structure = []
        self.level = 0
        self.tries = 0
        with open(fpath, 'r')as file:
            for line in file:
                if 'level' in line:
                    line = line.strip().split()
                    self.level = int(line[-1])
                elif 'end' in line:
                    self.level_map[(self.level, self.tries)] = self.structure
                    self.structure = []
                elif 'tries' in line:
                    line = line.strip().split()
                    self.tries = int(line[-1])
                else:
                    row = list(map(int, line.strip().split()))
                    self.structure.append(row)

    def get_level(self):
        return self.level
    
    def get_map(self):
        return self.level_map
    
    def get_tries(self):
        return self.tries
    
class Graph:
    def __init__(self):
        self.adjList = dict()
        
    def addNode(self, node):
        if node not in self.adjList:
            self.adjList[node] = set()
        
    def addEdge(self, fromNode, toNode):
        if fromNode not in self.adjList:
            self.addNode(fromNode)
        if toNode not in self.adjList:
            self.addNode(toNode)

        self.adjList[fromNode].add(toNode)
        self.adjList[toNode].add(fromNode)

    def getNeighbours(self, node):
        return self.adjList.get(node, set())
    
    def hasNode(self, node):
        return node in self.adjList
    
    def getEdges(self):
        edges = []
        for fromNode, neighbours in self.adjList.items():
            for toNode in neighbours:
                edges.append((fromNode, toNode))
        return edges

    def __repr__(self):
        graph = ""
        for node, neighbours in self.adjList.items():
            graph += f"{node} -> {neighbours}\n"
        return graph

WIDTH = 1225
HEIGHT = 729
FILE_PATH = 'lvl.pygm'

class Game:
    def __init__(self):
        pygame.init()
        self.screen = pygame.display.set_mode((WIDTH, HEIGHT))
        pygame.display.set_caption("Colour Matching Palette")
        self.clock = pygame.time.Clock()

        # surfaces
        self.matrixSurface = pygame.Surface(((60 / 100) * WIDTH, (75 / 100) * HEIGHT))
        self.levelSurface = pygame.Surface(((90 / 100) * WIDTH, (15 / 100) * HEIGHT))
        self.paletteSurface = pygame.Surface(((30 / 100) * WIDTH, (75 / 100) * HEIGHT))
        self.submatrixSurface = pygame.Surface((self.matrixSurface.get_width() - 20, self.matrixSurface.get_height() - 20))
        self.retrySurface = pygame.Surface((self.screen.get_width(), self.screen.get_height()))
        self.gaugeSurface = pygame.Surface((self.paletteSurface.get_width() / 3, self.paletteSurface.get_height() - 20))

        # customs
        self.parser = LevelParser(FILE_PATH)
        self.levelStruct = self.parser.get_map()
        self.level = 1
        self.tries = next((tries for (lvl, tries) in self.levelStruct if lvl == self.level), None)
        self.actualTries = self.tries
        self.rectList = []
        self.pointedRect = None

        # palette [customs]
        self.paletteList = []
        self.choseColor = (255, 255, 255)
        self.selectedCircle = None
        self.goalColorCode = random.randint(1, 4)

        # graphs [customs]
        self.graph = Graph()
        self.connectNodes()

        # other [customs]
        self.levelCleared = False
        self.win = None
        self.font = pygame.font.SysFont('Consolas', 32)

        # custom cursor
        self.initialColor = (255, 255, 255)
        pygame.mouse.set_visible(False)

    def drawRect(self, rIdx, cIdx):
        colorDict = {
            1 : (255, 0, 0),
            2 : (0, 0, 255),
            3 : (0, 255, 0),
            4 : (255, 255, 0)
        }
        currCode = self.levelStruct[(self.level, self.tries)][rIdx][cIdx]
        currColor = colorDict[currCode]

        width = self.submatrixSurface.get_width() / len(self.levelStruct[(self.level, self.tries)][rIdx])
        height = self.submatrixSurface.get_height() / len(self.levelStruct[(self.level, self.tries)])
        x = cIdx * width
        y = rIdx * height
        currNode = pygame.Rect(x, y, width, height)

        currBock = pygame.draw.rect(self.submatrixSurface, color = currColor, rect = currNode)
        pygame.draw.rect(self.submatrixSurface, color = (0, 0, 0), rect = currNode, width = 2)

        if cIdx == 0:
            idxFont = self.font.render(f"{rIdx}", True, color = (255, 255, 255))
            self.submatrixSurface.blit(idxFont, (x + 5, y + 5))
        
        if rIdx == 0:
            idxFont = self.font.render(f"{cIdx}", True, color = (255, 255, 255))
            self.submatrixSurface.blit(idxFont, (x + 5, y + 5))

        self.rectList.append((currNode, (rIdx, cIdx)))

    def drawPalette(self, x = 0, y = 0, radius = 30):
        colorDict = {
            1 : (255, 0, 0),
            2 : (0, 0, 255),
            3 : (0, 255, 0),
            4 : (255, 255, 0)
        }

        totalColour = 4
        for colorNo in range(totalColour):
            currCode = colorNo + 1
            currColor = colorDict[currCode]

            y = 60 * (2 * currCode - 1)
            pygame.draw.circle(self.paletteSurface, color = currColor, center = (x, y), radius = radius)
            pygame.draw.circle(self.paletteSurface, color = currColor, center = (x, y), radius = radius + 6, width = 2)

            self.paletteList.append(pygame.Rect(x - radius, y - radius, 2 * radius, 2 * radius))

    def drawGauge(self):
        colorDict = {
            1 : (255, 0, 0),
            2 : (0, 0, 255),
            3 : (0, 255, 0),
            4 : (255, 255, 0)
        }
        currMatrix = self.levelStruct[(self.level, self.tries)]
        cellsFilled = 0
        cells = len(currMatrix) * len(currMatrix[0])

        rIdx = 0
        for row in currMatrix:
            cIdx = 0
            for col in currMatrix[rIdx]:
                currCode = currMatrix[rIdx][cIdx]
                if currCode == self.goalColorCode:
                    cellsFilled += 1
                cIdx += 1
            rIdx += 1

        cellWidth = self.gaugeSurface.get_width()
        cellHeight = self.gaugeSurface.get_height() / cells
        for cellIdx in range(cells):
            cell = pygame.Rect(0, cellIdx * cellHeight, cellWidth, cellHeight)
            pygame.draw.rect(self.gaugeSurface, color = colorDict[self.goalColorCode], rect = cell, width = 2)

        for cellIdx in range(cellsFilled):
            cellY = self.gaugeSurface.get_height() - (cellIdx + 1) * cellHeight
            cell = pygame.Rect(0, cellY, cellWidth, cellHeight)
            pygame.draw.rect(self.gaugeSurface, color = colorDict[self.goalColorCode], rect = cell)

        if cells == cellsFilled:
            self.win = True                

    def connectNodes(self):
        currMatrix = self.levelStruct[(self.level, self.tries)]
        self.graph = Graph()

        rIdx = 0
        for row in currMatrix:
            cIdx = 0
            for col in currMatrix[rIdx]:
                currCode = self.levelStruct[(self.level, self.tries)][rIdx][cIdx]
                self.graph.addNode((rIdx, cIdx, currCode))

                for dr, dc in [(-1, 0), (0, 1), (1, 0), (0, -1)]:
                    nr, nc = dr + rIdx, dc + cIdx
                    if 0 <= nr < len(currMatrix) and 0 <= nc < len(currMatrix[0]):
                        neighbourCode = currMatrix[nr][nc]
                        if neighbourCode == currCode:
                            self.graph.addEdge((rIdx, cIdx, currCode), (nr, nc, neighbourCode))
                cIdx += 1
            rIdx += 1

    def setColor(self):
        currMatrix = self.levelStruct[(self.level, self.tries)]
        colorDict = {
            1 : (255, 0, 0),
            2 : (0, 0, 255),
            3 : (0, 255, 0),
            4 : (255, 255, 0)
        }

        if self.pointedRect and self.selectedCircle:
            currCode = next((code for code, color in colorDict.items() if color == self.choseColor), None)

            rIdx = 0
            for row in currMatrix:
                cIdx = 0
                for col in currMatrix[rIdx]:
                    if self.pointedRect == (rIdx, cIdx):
                        oldCode = currMatrix[rIdx][cIdx]

                        if currCode != oldCode:
                            self.actualTries -= 1

                        neighbours = self.graph.getNeighbours((rIdx, cIdx, oldCode))
                        self.levelStruct[(self.level, self.tries)][rIdx][cIdx] = currCode

                        neighbours = self.get_allNeighbours(neighbours)

                        for neighbour in neighbours:
                            nr, nc, nCode = neighbour
                            self.levelStruct[(self.level, self.tries)][nr][nc] = currCode

                            print(neighbour)
                    cIdx += 1
                rIdx += 1
        self.connectNodes()

    def get_allNeighbours(self, nodeSet, visited = None):
        if visited is None:
            visited = set()
        
        for node in nodeSet:
            if node not in visited:
                visited.add(node)
                neighbours = self.graph.getNeighbours(node)
                self.get_allNeighbours(neighbours, visited)
        return visited
    
    def retry(self):
        # updating map again
        self.parser = LevelParser(FILE_PATH)
        self.levelStruct = self.parser.get_map()

        # updating data
        self.actualTries = self.tries
        self.rectList = []
        self.pointedRect = None
        self.paletteList = []
        self.choseColor = (255, 255, 255)
        self.selectedCircle = None

        # setting graphs again
        self.graph = Graph()
        self.connectNodes()

        if self.win:
            self.goalColorCode = random.randint(1, 4)

        # setting appearance again
        self.win = None
        pygame.mouse.set_visible(False)

    def update(self):
        while True:
            dt = self.clock.tick(60)

            # mouse pos
            mousePos = pygame.mouse.get_pos()
            offsetX = (5 / 100) * WIDTH + 10
            offsetY = (20 / 100) * HEIGHT + 10

            # event handling
            for event in pygame.event.get():
                if event.type == pygame.QUIT:
                    pygame.quit()
                    sys.exit()
                if event.type == pygame.MOUSEBUTTONDOWN:
                    for rect in self.rectList:
                        mouseX, mouseY = mousePos
                        relX = mouseX - offsetX
                        relY = mouseY - offsetY
                        if rect[0].collidepoint((relX, relY)):
                            self.pointedRect = rect[1]
                            print("Clicked\n", rect)
                            self.setColor()
                    for circle in self.paletteList:
                        mouseX, mouseY = mousePos
                        offsetX = (65 / 100) * WIDTH
                        offsetY = (20 / 100) * HEIGHT
                        relX = mouseX - offsetX
                        relY = mouseY - offsetY
                        centerX = (circle[0] + (circle[2]) / 2)
                        centerY = (circle[1] + (circle[2]) / 2)
                        px = relX - centerX
                        py = relY - centerY
                        if px * px + py * py <= ((circle[2]) / 2) ** 2:
                            self.choseColor = self.paletteSurface.get_at((int(relX), int(relY)))[:3]
                            self.selectedCircle = ((centerX, centerY), (circle[2] / 2))
                    if self.win is not None and not self.win:
                        if self.retryRect.collidepoint(event.pos):
                            self.retry()
                    if self.win is not None and self.win:
                        self.level += 1
                        self.tries = next((tries for (lvl, tries) in self.levelStruct if lvl == self.level), None)
                        self.retry()

            # surfaces color
            self.screen.fill((0, 0, 0))
            self.matrixSurface.fill((24, 24, 24))   #181818
            self.levelSurface.fill((18, 18, 18))    #121212
            self.paletteSurface.fill((21, 21, 21))  #151515
            self.submatrixSurface.fill((21, 21, 21))
            self.gaugeSurface.fill((24, 24, 24))

            # rects
            self.rectList = []
            lvlMatrix = self.levelStruct[(self.level, self.tries)]
            rIdx = 0
            for row in lvlMatrix:
                cIdx = 0
                for col in lvlMatrix[rIdx]:
                    self.drawRect(rIdx, cIdx)
                    cIdx += 1
                rIdx += 1

            # palette
            self.paletteList = []
            self.drawPalette(self.paletteSurface.get_width() / 3 - 50, 0)

            # gauge
            self.drawGauge()

            # check data
            if self.actualTries <= 0 and self.win is None:
                self.actualTries = 0
                self.win = False
                self.retrySurface.fill((255, 0, 0))

                self.retryRect = pygame.Rect(self.retrySurface.get_width() / 2 - 150, self.retrySurface.get_height() / 2 - 50, 300, 100)
                pygame.draw.rect(self.retrySurface, color = (255, 255, 255), rect = self.retryRect, width = 12)

                pygame.mouse.set_visible(True)

            # customs update
            levelFont = self.font.render(f"Level : {self.level}", True, color = (255, 255, 255))
            triesFont = self.font.render(f"Tries : {self.actualTries}", True, color = (255, 255, 255) if self.actualTries > 3 else (255, 0, 0))
            posFont   = self.font.render(f"Posit : {self.pointedRect}", True, color = (255, 255, 255))
            retryFont = self.font.render(f"Retry", True, color = (255, 255, 255))
            maxFont = self.font.render(f"Max", True, color = (255, 255, 255))
            minFont = self.font.render(f"Min", True, color = (255, 255, 255)) 

            # additional designs
            if self.selectedCircle and self.win is None:
                centerX, centerY = self.selectedCircle[0]
                pygame.draw.circle(self.paletteSurface, color = self.choseColor, center = (centerX, centerY), radius = self.selectedCircle[-1] + 10, width = 2)

            # surfaces render
            self.levelSurface.blit(levelFont, (self.levelSurface.get_width() / 12, self.levelSurface.get_height() / 2 - 12))
            self.levelSurface.blit(triesFont, (self.levelSurface.get_width() / 4, self.levelSurface.get_height() / 2 - 12))
            self.levelSurface.blit(posFont,   (self.levelSurface.get_width() / 2, self.levelSurface.get_height() / 2 - 12))
            self.paletteSurface.blit(maxFont, (self.paletteSurface.get_width() - self.gaugeSurface.get_width() - 80, 20))
            self.paletteSurface.blit(minFont, (self.paletteSurface.get_width() - self.gaugeSurface.get_width() - 80, self.paletteSurface.get_height() - 40))
            self.matrixSurface.blit(self.submatrixSurface, (10, 10))
            self.paletteSurface.blit(self.gaugeSurface, ((2 / 3) * self.paletteSurface.get_width(), 10))
            self.screen.blit(self.matrixSurface, ((5 / 100) * WIDTH, (20 / 100) * HEIGHT))
            self.screen.blit(self.levelSurface, ((5 / 100) * WIDTH, (5 / 100) * HEIGHT))
            self.screen.blit(self.paletteSurface, ((65 / 100) * WIDTH, (20 / 100) * HEIGHT))

            if self.win is not None and not self.win:
                self.retrySurface.blit(retryFont, (self.screen.get_width() / 2 - 36, self.screen.get_height() / 2 - 12))
                self.screen.blit(self.retrySurface, (0, 0))

            pygame.draw.circle(self.screen, self.choseColor, mousePos, 12)
            pygame.display.update()

Game().update()
