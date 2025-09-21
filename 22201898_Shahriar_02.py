from OpenGL.GL import *
from OpenGL.GLU import *
from OpenGL.GLUT import *
import time
import random
import sys
import math

#Window size
winWidth, winHeight = 500, 600

#Timing
lastFrameTime = time.time()

#Game Setup
isPlaying = True 
isPaused = False
isGameOver = False
score = 0

#Making the Diamond 
diamondSize = 12  
diamondX = random.randint(diamondSize + 10, winWidth - diamondSize - 10)
diamondY = winHeight - 80
diamondColor = (1.0, 0.2, 0.8)  #random color on spawn
baseFallSpeed = 120.0      #diamond speed
fallSpeed = baseFallSpeed 
fallAcceleration = 3.0     #increasing speed over time
speedIncreaseOnCatch = 5.0 # small speed bump each catch

#Diamon Catche(dcatcher)
dcatcherWidth = 120
dcatcherHeight = 18
dcatcherX = winWidth // 2
dcatcherY = 50  #fixed vertical position near bottom
dcatcherColor = (1.0, 1.0, 1.0)  #white
dcatcherSpeed = 300.0 

#Input
leftPressed = False
rightPressed = False

#Button size
buttonSize = 40
buttonMargin = 18

#button position 
restartButtonCenter = (buttonMargin + buttonSize // 2, winHeight - buttonMargin - buttonSize // 2)
playPauseButtonCenter = (winWidth // 2, winHeight - buttonMargin - buttonSize // 2)
quitButtonCenter = (winWidth - (buttonMargin + buttonSize // 2), winHeight - buttonMargin - buttonSize // 2)

pointSize = 3.0

#AABB collision
def hasCollided(box1, box2):
    return (box1['x'] < box2['x'] + box2['w'] and
            box1['x'] + box1['w'] > box2['x'] and
            box1['y'] < box2['y'] + box2['h'] and
            box1['y'] + box1['h'] > box2['y'])

#Main Algorithm Work 
def findZoneByDelta(dx, dy):
    if abs(dx) >= abs(dy):
        if dx >= 0 and dy >= 0:
            return 0
        if dx <= 0 and dy >= 0:
            return 3
        if dx <= 0 and dy <= 0:
            return 4
        if dx >= 0 and dy <= 0:
            return 7
    else:
        if dx >= 0 and dy >= 0:
            return 1
        if dx <= 0 and dy >= 0:
            return 2
        if dx <= 0 and dy <= 0:
            return 5
        if dx >= 0 and dy <= 0:
            return 6
    return 0 

def convertToZone0(zone, x, y):
    if zone == 0:
        return x, y
    if zone == 1:
        return y, x
    if zone == 2:
        return y, -x
    if zone == 3:
        return -x, y
    if zone == 4:
        return -x, -y
    if zone == 5:
        return -y, -x
    if zone == 6:
        return -y, x
    if zone == 7:
        return x, -y
    return x, y

def convertFromZone0(zone, x, y):
    if zone == 0:
        return x, y
    if zone == 1:
        return y, x
    if zone == 2:
        return -y, x
    if zone == 3:
        return -x, y
    if zone == 4:
        return -x, -y
    if zone == 5:
        return -y, -x
    if zone == 6:
        return y, -x
    if zone == 7:
        return x, -y
    return x, y

def drawPoint(x, y):
    glVertex2i(int(round(x)), int(round(y)))

def MidPointLineDrawingAlgorithm(x1, y1, x2, y2, color=(1.0, 1.0, 1.0)):
    x1_i, y1_i = int(round(x1)), int(round(y1))
    x2_i, y2_i = int(round(x2)), int(round(y2))

    dx = x2_i - x1_i
    dy = y2_i - y1_i

    if dx == 0 and dy == 0:
        glColor3f(*color)
        glBegin(GL_POINTS)
        drawPoint(x1_i, y1_i)
        glEnd()
        return

    zone = findZoneByDelta(dx, dy)

    #Translate so (x1,y1) -> (0,0); second point becomes (dx, dy)
    relX2, relY2 = dx, dy

    #Mapping the second point to zone 0 coordinates
    zx2, zy2 = convertToZone0(zone, relX2, relY2)
    zx2 = int(round(zx2))
    zy2 = int(round(zy2))

    #Ensuring we iterate from x=0 to x=dx_z
    if zx2 < 0:
        return MidPointLineDrawingAlgorithm(x2_i, y2_i, x1_i, y1_i, color)

    #Midpoint algorithm in zone 0 from (0,0) to (zx2, zy2)
    dx_z = zx2
    dy_z = zy2

    d = 2 * dy_z - dx_z
    dE = 2 * dy_z
    dNE = 2 * (dy_z - dx_z)
    x = 0
    y = 0

    glColor3f(*color)
    glBegin(GL_POINTS)
    for x in range(0, dx_z + 1):
        #Converting (x,y) from zone0 back to original zone, then translate by x1,y1
        convX, convY = convertFromZone0(zone, x, y)
        plotX = convX + x1_i
        plotY = convY + y1_i
        drawPoint(plotX, plotY)

        if d > 0:
            d += dNE
            y += 1
        else:
            d += dE
    glEnd()

def drawDiamond(cx, cy, size, color):
    #corners
    top = (cx, cy + size)
    right = (cx + size, cy)
    bottom = (cx, cy - size)
    left = (cx - size, cy)
    #four edges
    MidPointLineDrawingAlgorithm(top[0], top[1], right[0], right[1], color)
    MidPointLineDrawingAlgorithm(right[0], right[1], bottom[0], bottom[1], color)
    MidPointLineDrawingAlgorithm(bottom[0], bottom[1], left[0], left[1], color)
    MidPointLineDrawingAlgorithm(left[0], left[1], top[0], top[1], color)

def drawdCatcher(centerX, centerY, width, height, color):
    halfW = width / 2
    halfH = height / 2
    topLeft = (centerX - halfW, centerY + halfH)
    topRight = (centerX + halfW, centerY + halfH)
    bottomRight = (centerX + halfW * 0.9, centerY - halfH) #Multiplying bottom right x by 0.9 to make it smaller
    bottomLeft = (centerX - halfW * 0.9, centerY - halfH)

    MidPointLineDrawingAlgorithm(topLeft[0], topLeft[1], topRight[0], topRight[1], color)
    MidPointLineDrawingAlgorithm(topRight[0], topRight[1], bottomRight[0], bottomRight[1], color)
    MidPointLineDrawingAlgorithm(bottomRight[0], bottomRight[1], bottomLeft[0], bottomLeft[1], color)
    MidPointLineDrawingAlgorithm(bottomLeft[0], bottomLeft[1], topLeft[0], topLeft[1], color)

def drawRestartButton(centerX, centerY):
    cx, cy = centerX, centerY
    s = buttonSize // 2
    color = (0.0, 0.9, 0.8)
    p1 = (cx - s, cy)  #left side
    p2 = (cx + s, cy + s)
    p3 = (cx + s, cy - s)
    MidPointLineDrawingAlgorithm(p1[0], p1[1], p2[0], p2[1], color)
    MidPointLineDrawingAlgorithm(p2[0], p2[1], p3[0], p3[1], color)
    MidPointLineDrawingAlgorithm(p3[0], p3[1], p1[0], p1[1], color)

def drawPPButton(centerX, centerY, playing): #(Play/Pause--PP)
    cx, cy = centerX, centerY
    s = buttonSize // 2
    color = (1.0, 0.6, 0.0)
    if playing and not isPaused:
        barW = s * 0.35
        barH = s * 0.9
        leftRect = (cx - barW - 6, cy - barH / 2, barW * 2, barH)
        rightRect = (cx + 6, cy - barH / 2, barW * 2, barH)
        x, y, w, h = leftRect
        MidPointLineDrawingAlgorithm(x, y, x + w, y, color)
        MidPointLineDrawingAlgorithm(x + w, y, x + w, y + h, color)
        MidPointLineDrawingAlgorithm(x + w, y + h, x, y + h, color)
        MidPointLineDrawingAlgorithm(x, y + h, x, y, color)
        #right rectangle 
        x, y, w, h = rightRect
        MidPointLineDrawingAlgorithm(x, y, x + w, y, color)
        MidPointLineDrawingAlgorithm(x + w, y, x + w, y + h, color)
        MidPointLineDrawingAlgorithm(x + w, y + h, x, y + h, color)
        MidPointLineDrawingAlgorithm(x, y + h, x, y, color)
    else:
        p1 = (cx - s * 0.5, cy - s)
        p2 = (cx - s * 0.5, cy + s)
        p3 = (cx + s, cy)
        MidPointLineDrawingAlgorithm(p1[0], p1[1], p2[0], p2[1], color)
        MidPointLineDrawingAlgorithm(p2[0], p2[1], p3[0], p3[1], color)
        MidPointLineDrawingAlgorithm(p3[0], p3[1], p1[0], p1[1], color)

def drawQuitButton(centerX, centerY):
    cx, cy = centerX, centerY
    s = buttonSize // 2
    color = (1.0, 0.2, 0.2)
    MidPointLineDrawingAlgorithm(cx - s, cy - s, cx + s, cy + s, color)
    MidPointLineDrawingAlgorithm(cx - s, cy + s, cx + s, cy - s, color)

def placeNewDiamond():
    global diamondX, diamondY, diamondColor
    diamondX = random.randint(diamondSize + 10, winWidth - diamondSize - 10)
    diamondY = winHeight - 80
    palette = [(1.0, 0.5, 0.2), (0.9, 0.2, 0.8), (0.2, 0.8, 1.0), (0.2, 1.0, 0.3), (1.0, 0.9, 0.2)]
    diamondColor = random.choice(palette)

def resetGame():
    global score, fallSpeed, isGameOver, catcherColor, isPaused, isPlaying, lastFrameTime
    score = 0
    fallSpeed = baseFallSpeed
    isGameOver = False
    catcherColor = (1.0, 1.0, 1.0)
    isPaused = False
    lastFrameTime = time.time()
    placeNewDiamond()
    print("Starting Over")

def specialKeyPressed(key, x, y):
    global leftPressed, rightPressed
    if key == GLUT_KEY_LEFT:
        leftPressed = True
    elif key == GLUT_KEY_RIGHT:
        rightPressed = True

def specialKeyUp(key, x, y):
    global leftPressed, rightPressed
    if key == GLUT_KEY_LEFT:
        leftPressed = False
    elif key == GLUT_KEY_RIGHT:
        rightPressed = False

def regularKeyPressed(key, x, y):
    global isPlaying
    k = key.decode('utf-8') if isinstance(key, bytes) else key
    if k == '\x1b':  #ESC key
        print(f"Goodbye. Score: {score}")
        try:
            glutLeaveMainLoop()
        except Exception:
            sys.exit(0)

def mouseClick(button, state, x, y):
    if state != GLUT_DOWN:
        return
    glY = winHeight - y
    glX = x
    bx, by = restartButtonCenter
    if (abs(glX - bx) <= buttonSize and abs(glY - by) <= buttonSize):
        #restart clicked
        resetGame()
        return

    bx, by = playPauseButtonCenter
    if (abs(glX - bx) <= buttonSize and abs(glY - by) <= buttonSize):
        #toggle play/pause
        togglePause()
        return

    bx, by = quitButtonCenter
    if (abs(glX - bx) <= buttonSize and abs(glY - by) <= buttonSize):
        print(f"Goodbye. Score: {score}")
        try:
            glutLeaveMainLoop()
        except Exception:
            sys.exit(0)
        return

def togglePause():
    global isPaused
    if isGameOver:
        return
    isPaused = not isPaused

#main display logic

def updateGameState(deltaTime):
    global diamondY, fallSpeed, isGameOver, score, dcatcherX, dcatcherColor
    if isPaused or isGameOver:
        return

    #increasing difficulty gradually
    fallSpeed += fallAcceleration * deltaTime

    #Updates diamond position(always vertically obviously)
    diamondY -= fallSpeed * deltaTime

    #Move catcher based on key states
    if leftPressed and not rightPressed:
        catcherX_new = dcatcherX - dcatcherSpeed * deltaTime
        setCatcherX(catcherX_new)
    elif rightPressed and not leftPressed:
        catcherX_new = dcatcherX + dcatcherSpeed * deltaTime
        setCatcherX(catcherX_new)

    #check collision(AABB)
    diamondBox = {
        'x': diamondX - diamondSize,
        'y': diamondY - diamondSize,
        'w': 2 * diamondSize,
        'h': 2 * diamondSize
    }
    catcherBox = {
        'x': dcatcherX - dcatcherWidth / 2,
        'y': dcatcherY - dcatcherHeight / 2,
        'w': dcatcherWidth,
        'h': dcatcherHeight
    }

    if hasCollided(diamondBox, catcherBox):
        #if Caught!
        score += 1
        print("Score:", score)
        fallSpeed += speedIncreaseOnCatch
        placeNewDiamond()
        return

    #if missed
    if diamondY + diamondSize < 0:
        #Game over
        isGameOver = True
        dcatcherColor = (1.0, 0.2, 0.2)  #red
        print("Game Over. Score:", score)

def setCatcherX(newX):
    global dcatcherX
    halfW = dcatcherWidth / 2
    minX = halfW + 5
    maxX = winWidth - halfW - 5
    if newX < minX:
        dcatcherX = minX
    elif newX > maxX:
        dcatcherX = maxX
    else:
        dcatcherX = newX

def display():
    global lastFrameTime
    #Delta time
    now = time.time()
    deltaTime = now - lastFrameTime
    if deltaTime > 0.1:
        deltaTime = 0.1
    lastFrameTime = now
    updateGameState(deltaTime)

    #clear screen
    glClear(GL_COLOR_BUFFER_BIT)
    glPointSize(pointSize)

    #draw buttons
    drawRestartButton(restartButtonCenter[0], restartButtonCenter[1])
    drawPPButton(playPauseButtonCenter[0], playPauseButtonCenter[1], isPlaying and not isPaused)
    drawQuitButton(quitButtonCenter[0], quitButtonCenter[1])
    if not isGameOver:
        drawDiamond(diamondX, diamondY, diamondSize, diamondColor)
    drawdCatcher(dcatcherX, dcatcherY, dcatcherWidth, dcatcherHeight, dcatcherColor)
    glutSwapBuffers()

    #keeps the display callback being called repeatedly
    glutPostRedisplay()

def initialize():
    glClearColor(0.05, 0.05, 0.12, 1.0)  #dark blue background
    glMatrixMode(GL_PROJECTION)
    glLoadIdentity()
    gluOrtho2D(0, winWidth, 0, winHeight)
    glMatrixMode(GL_MODELVIEW)
    glLoadIdentity()

def main():
    global lastFrameTime
    glutInit(sys.argv)
    glutInitDisplayMode(GLUT_DOUBLE | GLUT_RGB)
    glutInitWindowSize(winWidth, winHeight)
    glutInitWindowPosition(100, 100)
    glutCreateWindow(b"Catch the Diamonds - Midpoint Line Algorithm")
    initialize()
    glutDisplayFunc(display)
    glutSpecialFunc(specialKeyPressed)
    try:
        glutSpecialUpFunc(specialKeyUp)
    except Exception:
        pass
    glutKeyboardFunc(regularKeyPressed)
    try:
        glutMouseFunc(mouseClick)
    except Exception:
        pass
    lastFrameTime = time.time()
    placeNewDiamond()
    glutMainLoop()

if __name__ == "__main__":
    main()
