#-----------------Task01------------------
from OpenGL.GL import *
from OpenGL.GLUT import *
from OpenGL.GLU import *
import random
isRaining = True #for making rain start or stop

screenWidth, screenHeight = 500, 500 #height and width of the screen
bgColor = 1.0
rainDirection = 0
numRaindrops = 500
windowWidth, windowHeight = 800, 600 #window size in my canvus

xMin, xMax = -windowWidth / 2, windowWidth / 2
yMin, yMax = -windowHeight / 2, windowHeight / 2

raindrops = [[random.uniform(xMin, xMax), random.uniform(yMin, yMax), random.random()] for i in range(numRaindrops)]

def hsvToRgb(h, s=1.0, v=1.0): #to generate random color for raindrops
    h_i = int(h * 6) % 6
    f = h * 6 - h_i
    p, q, t = v * (1 - s), v * (1 - f * s), v * (1 - (1 - f) * s)
    return [(v, t, p), (q, v, p), (p, v, t), (p, q, v), (t, p, v), (v, p, q)][h_i]

def drawGround():
    glColor3f(0.5, 0.25, 0.0)
    glBegin(GL_TRIANGLES)
    glVertex2f(-500, -500)
    glVertex2f(500, -500)
    glVertex2f(500, 100)
    glVertex2f(-500, -500)
    glVertex2f(-500, 100)
    glVertex2f(500, 100)
    glEnd()

def drawTrees():
    glColor3f(0.0, 1.0, 0.0)  #Green color
    for i in range(-500, 500, 60): 
        glBegin(GL_TRIANGLES)
        glVertex2f(i, -100)         #Left base
        glVertex2f(i + 30, -40)     #Top point
        glVertex2f(i + 60, -100)    #Right base
        glEnd()


def drawHouse():
    houseColor = [1.0 - bgColor / 3, 0.9 - bgColor / 4, 0.8 - bgColor / 4]
    doorColor = [0.2 + bgColor / 2, 0.6 + bgColor / 4, 1.0]

    #Roof 
    glColor3f(0.4, 0.0, 0.8)
    glBegin(GL_TRIANGLES)
    glVertex2f(-200, -100)
    glVertex2f(200, -100)
    glVertex2f(0, 50) #Peak of the roof
    glEnd()

    #Body 
    glColor3f(*houseColor)
    glBegin(GL_TRIANGLES)
    glVertex2f(-180, -100); glVertex2f(-180, -260); glVertex2f(180, -260)
    glVertex2f(-180, -100); glVertex2f(180, -100); glVertex2f(180, -260)
    glEnd()

    #Door knob 
    glColor3f(0, 0, 0)
    glPointSize(6)
    glBegin(GL_POINTS)
    glVertex2f(15, -220)
    glEnd()

    #Windows 
    for wx in [-80, 80]:
        glColor3f(*doorColor)
        glBegin(GL_TRIANGLES)
        glVertex2f(wx - 30, -140); glVertex2f(wx - 30, -200); glVertex2f(wx + 30, -200)
        glVertex2f(wx - 30, -140); glVertex2f(wx + 30, -140); glVertex2f(wx + 30, -200)
        glEnd()

        #Window cross
        glColor3f(0, 0, 0)
        glBegin(GL_LINES)
        glVertex2f(wx, -140); glVertex2f(wx, -200)
        glVertex2f(wx - 30, -170); glVertex2f(wx + 30, -170)
        glEnd()

    #Door 
    glColor3f(*doorColor)
    glBegin(GL_TRIANGLES)
    glVertex2f(-25, -260); glVertex2f(-25, -180); glVertex2f(25, -180)
    glVertex2f(25, -180); glVertex2f(25, -260); glVertex2f(-25, -260)
    glEnd()



def drawRain():
    glBegin(GL_LINES)
    for drop in raindrops:
        r, g, b = hsvToRgb(drop[2])
        glColor3f(r, g, b)
        glVertex2f(drop[0], drop[1])
        glVertex2f(drop[0] + rainDirection * 4, drop[1] - 18)
    glEnd()

def updateRain():
    for drop in raindrops:
        drop[0] += rainDirection
        drop[1] -= 10
        drop[2] = (drop[2] + 0.01) % 1.0
        if drop[1] < yMin - 20:
            drop[0] = random.uniform(xMin, xMax)
            drop[1] = random.uniform(yMax, yMax + 100)

def keyboardListener(key, x, y):
    global bgColor, isRaining
    if key == b'b':
        bgColor -= 0.01
        if bgColor < 0.0:
            bgColor = 1.0
    elif key == b'r':
        isRaining = not isRaining  #rain on/off
    glutPostRedisplay()


def specialKeyListener(key, x, y):
    global rainDirection
    if key == GLUT_KEY_LEFT:
        rainDirection = max(rainDirection - 1, -10)
    elif key == GLUT_KEY_RIGHT:
        rainDirection = min(rainDirection + 1, 10)
    glutPostRedisplay()

def display():
    glClear(GL_COLOR_BUFFER_BIT | GL_DEPTH_BUFFER_BIT)
    glClearColor(bgColor, bgColor, bgColor, 1.0)

    glMatrixMode(GL_MODELVIEW)
    glLoadIdentity()
    gluLookAt(0, 0, 300, 0, 0, 0, 0, 1, 0)

    drawGround()
    drawTrees()
    drawHouse()
    if isRaining:
        drawRain()


    glutSwapBuffers()

def animate():
    if isRaining:
        updateRain()

    glutPostRedisplay()

def init():
    glClearColor(1, 1, 1, 1)
    glMatrixMode(GL_PROJECTION)
    glLoadIdentity()
    gluPerspective(104, 1, 1, 1000.0)

glutInit()
glutInitWindowSize(screenWidth, screenHeight)
glutInitWindowPosition(100, 100)
glutInitDisplayMode(GLUT_DEPTH | GLUT_DOUBLE | GLUT_RGB)
glutCreateWindow(b"Task01")
init()
glutDisplayFunc(display)
glutIdleFunc(animate)
glutKeyboardFunc(keyboardListener)
glutSpecialFunc(specialKeyListener)
glutMainLoop()





#---------------------Task02---------------------
from OpenGL.GL import *
from OpenGL.GLUT import *
from OpenGL.GLU import *
import random

#Global State
pointsData = []
isFrozen = False
blinkEnabled = False
showVisible = True
frameCounter = 0

#Constants
initialSpeed = 0.005
blinkFrameIinterval = 30

#Mouse click
def convertMouseToGL(x, y):
    w = glutGet(GLUT_WINDOW_WIDTH)
    h = glutGet(GLUT_WINDOW_HEIGHT)
    glX = (x / w) * 2 - 1
    glY = ((h - y) / h) * 2 - 1
    return glX, glY

#new point addition
def addRandomPoint(x, y):
    color = (random.random(), random.random(), random.random())
    direction = random.choice([-1, 1]), random.choice([-1, 1])
    pointsData.append({
        "x": x,
        "y": y,
        "dx": direction[0],
        "dy": direction[1],
        "color": color,
        "speed": initialSpeed
    })

#blinking logic
def runLogic():
    global showVisible, frameCounter

    if isFrozen:
        return
    
    for pt in pointsData:
        pt["x"] += pt["dx"] * pt["speed"]
        pt["y"] += pt["dy"] * pt["speed"]

        if abs(pt["x"]) > 1.0:
            pt["dx"] *= -1
        if abs(pt["y"]) > 1.0:
            pt["dy"] *= -1

    if blinkEnabled:
        frameCounter += 1
        if frameCounter >= blinkFrameIinterval:
            showVisible = not showVisible
            frameCounter = 0
    else:
        showVisible = True  
        frameCounter = 0

#Display function
def renderFrame():
    runLogic()
    glClear(GL_COLOR_BUFFER_BIT)
    glPointSize(6)
    glBegin(GL_POINTS)
    for pt in pointsData:
        if blinkEnabled and not showVisible:
            glColor3f(0.0, 0.0, 0.0)
        else:
            glColor3f(*pt["color"])
        glVertex2f(pt["x"], pt["y"])
    glEnd()
    glutSwapBuffers()

#Keyboard input (spacebar to freeze/unfreeze)
def handleKeyboard(key, x, y):
    global isFrozen
    if key == b' ':
        isFrozen = not isFrozen

#Special key input(arrow keys)
def handleSpecialKey(key, x, y):
    if isFrozen:
        return
    scale = 1.2 if key == GLUT_KEY_UP else 0.8 if key == GLUT_KEY_DOWN else 1.0
    for pt in pointsData:
        pt["speed"] *= scale

#Mouse click input
def handleMouse(button, state, x, y):
    global blinkEnabled

    if state != GLUT_DOWN or isFrozen:
        return

    glX, glY = convertMouseToGL(x, y)

    if button == GLUT_RIGHT_BUTTON:
        addRandomPoint(glX, glY)
    elif button == GLUT_LEFT_BUTTON:
        blinkEnabled = not blinkEnabled

#OpenGL initialization
glutInit()
glutInitDisplayMode(GLUT_DOUBLE | GLUT_RGB)
glutInitWindowSize(500, 500)
glutCreateWindow(b"Task 02")
glClearColor(0, 0, 0, 1)
gluOrtho2D(-1, 1, -1, 1)

glutDisplayFunc(renderFrame)
glutIdleFunc(renderFrame)
glutKeyboardFunc(handleKeyboard)
glutSpecialFunc(handleSpecialKey)
glutMouseFunc(handleMouse)

glutMainLoop()

