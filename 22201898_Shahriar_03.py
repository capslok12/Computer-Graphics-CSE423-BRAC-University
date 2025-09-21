from OpenGL.GL import *
from OpenGL.GLU import *
from OpenGL.GLUT import *
from math import sin, cos, radians, sqrt, degrees, acos
import random

#Window and camera configuration
windowWidth = 1000
windowHeight = 800
fieldOfView = 120.0
aspectRatio = windowWidth / float(windowHeight)

#Camera settings
cameraPosition = [0.0, 500.0, 500.0]
isFirstPersonMode = False

#Special camera modes
isCheatModeActive = False
isGunFollowActive = False

#Game state variables
isGameOver = False
playerLives = 5
playerScore = 0
missedShotCount = 0

#World boundaries
gridSize = 600.0
wallHeightValue = 100.0

#Player state
playerPosition = [0.0, 0.0, 0.0]
playerRotationAngle = 0.0          #Rotation around Z-axis in degrees
playerDeathAngle = 0.0             #Angle for death animation
movementSpeed = 30.0
rotationSpeed = 10.0
gunBarrelLength = 80.0

#Bullet properties
bulletVelocity = 10.0
bulletHeight = 100.0
activeBullets = []                 #List of dictionaries: {position:[x,y,z], angle:degrees}

#Enemy properties
enemyMovementSpeed = 0.05
enemySize = 50.0
activeEnemies = []                 #List of dictionaries: {position:[x,y,z]}

#Animation timing
timeElapsed = 0.0

#Camera state management
previousCameraState = None  #(camX, camY, camZ, lookX, lookY, lookZ)

#Helper functions
def createNewEnemy():
    #Spawn a new enemy at a random position within the grid
    xPos = random.randint(-int(gridSize) + 50, int(gridSize) - 50)
    yPos = random.randint(-int(gridSize) + 50, int(gridSize) - 50)
    activeEnemies.append({"position": [float(xPos), float(yPos), 50.0]})

def maintainEnemyCount():
    #Ensure there are always 5 enemies in the game
    while len(activeEnemies) < 5:
        createNewEnemy()

def displayTextOnScreen(xPos, yPos, textString, fontType=GLUT_BITMAP_HELVETICA_18):
    #Render text at specified screen coordinates
    glColor3f(1.0, 1.0, 1.0)
    glMatrixMode(GL_PROJECTION)
    glPushMatrix()
    glLoadIdentity()
    gluOrtho2D(0.0, windowWidth, 0.0, windowHeight)

    glMatrixMode(GL_MODELVIEW)
    glPushMatrix()
    glLoadIdentity()
    glRasterPos2f(xPos, yPos)
    for character in textString:
        glutBitmapCharacter(fontType, ord(character))

    glPopMatrix()
    glMatrixMode(GL_PROJECTION)
    glPopMatrix()
    glMatrixMode(GL_MODELVIEW)

#Drawing functions
def drawPlayerCharacter():
    global playerDeathAngle
    quadricObject = gluNewQuadric()

    glPushMatrix()
    #Position and orientation the player
    glTranslatef(playerPosition[0], playerPosition[1], playerPosition[2])
    glRotatef(180.0, 0.0, 0.0, 1.0)   #initial orientation adjustment
    glRotatef(playerRotationAngle, 0.0, 0.0, 1.0)

    #if game over
    if isGameOver:
        glRotatef(playerDeathAngle, 0.0, 1.0, 0.0)

    #Torso(green rectangular prism)
    glPushMatrix()
    glColor3f(0.05, 0.6, 0.2)
    glTranslatef(0.0, 0.0, 100.0)
    glScalef(0.6, 1.0, 2.0)
    glutSolidCube(50.0)
    glPopMatrix()

    #Head(black sphere)
    glPushMatrix()
    glColor3f(0.0, 0.0, 0.0)
    glTranslatef(0.0, 0.0, 165.0)
    gluSphere(quadricObject, 15.0, 20, 20)
    glPopMatrix()

    #Arms(skin color cylinders)
    glColor3f(1.0, 0.8, 0.6)
    #Left arm
    glPushMatrix()
    glTranslatef(0.0, 30.0, 125.0)
    glRotatef(-90.0, 0.0, 1.0, 0.0)
    gluCylinder(quadricObject, 8.0, 4.0, 50.0, 12, 3)
    glPopMatrix()

    #Right arm
    glPushMatrix()
    glTranslatef(0.0, -30.0, 125.0)
    glRotatef(-90.0, 0.0, 1.0, 0.0)
    gluCylinder(quadricObject, 8.0, 4.0, 50.0, 12, 3)
    glPopMatrix()

    #shoulder joints
    glPushMatrix()
    glColor3f(0.9, 0.6, 0.6)
    glPushMatrix(); glTranslatef(0.0, 30.0, 125.0); gluSphere(quadricObject, 6.0, 12, 12); glPopMatrix()
    glPushMatrix(); glTranslatef(0.0, -30.0, 125.0); gluSphere(quadricObject, 6.0, 12, 12); glPopMatrix()
    glPopMatrix()

    #Gun(grey cylinder)
    glPushMatrix()
    glColor3f(0.5, 0.5, 0.5)
    glTranslatef(0.0, 10.0, 125.0)
    glRotatef(-90.0, 0.0, 1.0, 0.0)
    gluCylinder(quadricObject, 10.0, 4.0, 60.0, 12, 3)
    glPopMatrix()

    #Legs(blue cylinders)
    glColor3f(0.0, 0.0, 1.0)
    #Left leg
    glPushMatrix()
    glTranslatef(-12.0, 0.0, 50.0)
    glRotatef(180.0, 1.0, 0.0, 0.0)
    gluCylinder(quadricObject, 14.0, 12.0, 80.0, 12, 3)
    glPopMatrix()

    #Right leg
    glPushMatrix()
    glTranslatef(12.0, 0.0, 50.0)
    glRotatef(180.0, 1.0, 0.0, 0.0)
    gluCylinder(quadricObject, 14.0, 12.0, 80.0, 12, 3)
    glPopMatrix()

    #Feet(flattened cubes)
    glPushMatrix()
    glColor3f(0.0, 0.0, 0.25)
    glPushMatrix()
    glTranslatef(-12.0, 0.0, -30.0)
    glScalef(1.5, 2.0, 0.4)
    glutSolidCube(16.0)
    glPopMatrix()
    glPushMatrix()
    glTranslatef(12.0, 0.0, -30.0)
    glScalef(1.5, 2.0, 0.4)
    glutSolidCube(16.0)
    glPopMatrix()
    glPopMatrix()

    glPopMatrix()  

def drawEnemyCharacters():
    pulseScale = 1.0 + 0.2 * sin(timeElapsed) #(Basically helps to oscillate or getting big and small continuously) 1.0 + 0.2 * sin(timeElapsed): Shifts the range from (-0.2 to +0.2) to (0.8 to 1.2) This creates a scaling factor that pulsates between 80% and 120% of normal size
    for enemy in activeEnemies:
        glPushMatrix()
        glTranslatef(enemy["position"][0], enemy["position"][1], enemy["position"][2])
        glScalef(pulseScale, pulseScale, pulseScale)
        glColor3f(1.0, 0.0, 0.0)
        glutSolidSphere(enemySize, 16, 12)
        glColor3f(0.0, 0.0, 0.0)
        glTranslatef(0.0, 0.0, enemySize * 0.6)
        glutSolidSphere(enemySize * 0.45, 12, 10)
        glPopMatrix()

def drawActiveBullets():
    glColor3f(1.0, 0.9, 0.0)
    for bullet in activeBullets:
        glPushMatrix()
        glTranslatef(bullet["position"][0], bullet["position"][1], bullet["position"][2])
        glutSolidCube(10.0)
        glPopMatrix()

def drawGameFloor():
    glBegin(GL_QUADS)
    for i in range(-int(gridSize), int(gridSize), 100):
        for j in range(-int(gridSize), int(gridSize), 100):
            if ((i // 100) + (j // 100)) % 2 == 0:
                glColor3f(1.0, 1.0, 1.0)
            else:
                glColor3f(0.7, 0.5, 0.95)
            glVertex3f(i, j, 0.0)
            glVertex3f(i + 100, j, 0.0)
            glVertex3f(i + 100, j + 100, 0.0)
            glVertex3f(i, j + 100, 0.0)
    glEnd()

def drawBoundaryWalls():
    glBegin(GL_QUADS)
    #oop wall (blue)
    glColor3f(0.0, 0.0, 1.0)
    drawWallSegment(-gridSize, -gridSize, gridSize, -gridSize)
    #left wall (cyan)
    glColor3f(0.0, 1.0, 1.0)
    drawWallSegment(-gridSize, gridSize, -gridSize, -gridSize)
    #Bottom wall (yellow)
    glColor3f(1.0, 1.0, 0.0)
    drawWallSegment(-gridSize, gridSize, gridSize, gridSize)
    #Right wall (magenta)
    glColor3f(1.0, 0.0, 1.0)
    drawWallSegment(gridSize, gridSize, gridSize, -gridSize)
    glEnd()

def drawWallSegment(x1, y1, x2, y2):
    glVertex3f(x1, y1, 0.0)
    glVertex3f(x2, y2, 0.0)
    glVertex3f(x2, y2, wallHeightValue)
    glVertex3f(x1, y1, wallHeightValue)

#Game logic functions
def checkAABBCollision(point1, radius1, point2, radius2):
    #Check for 2D axis-aligned bounding box collision
    return abs(point1[0] - point2[0]) <= (radius1 + radius2) and abs(point1[1] - point2[1]) <= (radius1 + radius2)

def getDirectionFromAngle(angleDegrees):
    #Convert angle to direction vector
    return cos(radians(angleDegrees)), sin(radians(angleDegrees))

def normalizeVector(dx, dy):
    #Normalize a 2D vector
    magnitude = sqrt(dx * dx + dy * dy)
    if magnitude < 1e-6:
        return 0.0, 0.0
    return dx / magnitude, dy / magnitude

def checkLineOfSight(playerPos, playerAngle, enemyPos, tolerance=1.0):
#Check if enemy is in player's line of sight
    gunDirX, gunDirY = getDirectionFromAngle(playerAngle)
    enemyDirX, enemyDirY = enemyPos[0] - playerPos[0], enemyPos[1] - playerPos[1]
    enemyDirX, enemyDirY = normalizeVector(enemyDirX, enemyDirY)
    dotProduct = max(-1.0, min(1.0, gunDirX * enemyDirX + gunDirY * enemyDirY))
    angleDifference = degrees(acos(dotProduct))
    return abs(angleDifference) <= tolerance

def fireNewBullet():
   #Create a new bullet at the gun barrel position
    bulletX = playerPosition[0] + gunBarrelLength * cos(radians(playerRotationAngle))
    bulletY = playerPosition[1] + gunBarrelLength * sin(radians(playerRotationAngle))
    activeBullets.append({"position": [bulletX, bulletY, bulletHeight], "angle": playerRotationAngle})

def toggleCameraPerspective():
    #Switch between first-person and third-person camera views
    global isFirstPersonMode, fieldOfView, cameraPosition
    isFirstPersonMode = not isFirstPersonMode
    if isFirstPersonMode:
        fieldOfView = 90.0
    else:
        fieldOfView = 120.0
        cameraPosition = [0.0, 500.0, 500.0]

def resetGameState():
    global isGameOver, playerLives, playerScore, missedShotCount
    global playerPosition, playerRotationAngle, playerDeathAngle
    global activeEnemies, activeBullets, isCheatModeActive, isGunFollowActive, timeElapsed

    isGameOver = False
    playerLives = 5
    playerScore = 0
    missedShotCount = 0
    playerPosition[:] = [0.0, 0.0, 0.0]
    playerRotationAngle = 0.0
    playerDeathAngle = 0.0
    isCheatModeActive = False
    isGunFollowActive = False
    activeBullets.clear()
    activeEnemies.clear()
    timeElapsed = 0.0
    maintainEnemyCount()

def updateGameState():
    #Update all game elements each frame
    global timeElapsed, playerDeathAngle, missedShotCount, playerScore, playerLives, isGameOver

    if isGameOver:
        if playerDeathAngle < 90.0:
            playerDeathAngle += 2.0
        return

    timeElapsed += 0.05
    maintainEnemyCount()

    #Cheat mode:auto-rotation and auto-fire
    if isCheatModeActive:
        global playerRotationAngle
        playerRotationAngle += rotationSpeed * 0.25
        for enemy in activeEnemies:
            if checkLineOfSight(playerPosition, playerRotationAngle, enemy["position"], tolerance=1.0):
                fireNewBullet()
                break

    #Update bullet positions and check for boundary collisions
    for bullet in activeBullets[:]:
        dx, dy = getDirectionFromAngle(bullet["angle"])
        bullet["position"][0] += bulletVelocity * dx
        bullet["position"][1] += bulletVelocity * dy
        if abs(bullet["position"][0]) > gridSize or abs(bullet["position"][1]) > gridSize:
            activeBullets.remove(bullet)
            missedShotCount += 1
            if missedShotCount >= 10:
                isGameOver = True
                return

    #Check for bullet-enemy collisions
    for bullet in activeBullets[:]:
        for enemy in activeEnemies[:]:
            if checkAABBCollision(bullet["position"], 5.0, enemy["position"], enemySize):
                if bullet in activeBullets:
                    activeBullets.remove(bullet)
                if enemy in activeEnemies:
                    activeEnemies.remove(enemy)
                playerScore += 1
                createNewEnemy()
                break

    #check for player-enemy collisions
    for enemy in activeEnemies[:]:
        if checkAABBCollision(playerPosition, 25.0, enemy["position"], enemySize):
            activeEnemies.remove(enemy)
            playerLives -= 1
            if playerLives <= 0:
                isGameOver = True
                return

    #Enemy movement toward player
    for enemy in activeEnemies:
        dx = playerPosition[0] - enemy["position"][0]
        dy = playerPosition[1] - enemy["position"][1]
        dz = playerPosition[2] - enemy["position"][2]
        distance = sqrt(dx * dx + dy * dy + dz * dz)
        if distance > 1e-6:
            dx /= distance
            dy /= distance
            dz /= distance
            enemy["position"][0] += dx * enemyMovementSpeed
            enemy["position"][1] += dy * enemyMovementSpeed
            enemy["position"][2] += dz * enemyMovementSpeed

# Camera setup
def configureCamera():
    global previousCameraState

    glMatrixMode(GL_PROJECTION)
    glLoadIdentity()
    gluPerspective(fieldOfView, aspectRatio, 0.1, 1500.0)

    glMatrixMode(GL_MODELVIEW)
    glLoadIdentity()

    if isFirstPersonMode:
        #first-person camera positioned at player's head
        headHeight = 200.0
        shoulderOffset = -25.0
        backwardOffset = 75.0
        
        #Calculating camera position
        rightOffsetX = -sin(radians(playerRotationAngle)) * shoulderOffset
        rightOffsetY = cos(radians(playerRotationAngle)) * shoulderOffset
        backOffsetX = -cos(radians(playerRotationAngle)) * backwardOffset
        backOffsetY = -sin(radians(playerRotationAngle)) * backwardOffset

        #Calculating final camera position
        camX = playerPosition[0] + gunBarrelLength * cos(radians(playerRotationAngle)) * 0.25 + rightOffsetX + backOffsetX
        camY = playerPosition[1] + gunBarrelLength * sin(radians(playerRotationAngle)) * 0.25 + rightOffsetY + backOffsetY
        camZ = playerPosition[2] + headHeight

        #Calculating look-at point
        lookX = camX + cos(radians(playerRotationAngle))
        lookY = camY + sin(radians(playerRotationAngle))
        lookZ = camZ

        #Applying gun-follow effect if enabled
        if isCheatModeActive and isGunFollowActive:
            if previousCameraState is None:
                previousCameraState = (camX, camY, camZ, lookX, lookY, lookZ)
            smoothLookX = 0.85 * previousCameraState[3] + 0.15 * lookX
            smoothLookY = 0.85 * previousCameraState[4] + 0.15 * lookY
            smoothLookZ = lookZ
            previousCameraState = (camX, camY, camZ, smoothLookX, smoothLookY, smoothLookZ)
            gluLookAt(camX, camY, camZ, smoothLookX, smoothLookY, smoothLookZ, 0.0, 0.0, 1.0)
        else:
            previousCameraState = (camX, camY, camZ, lookX, lookY, lookZ)
            gluLookAt(camX, camY, camZ, lookX, lookY, lookZ, 0.0, 0.0, 1.0)
    else:
        #Third person camera
        gluLookAt(cameraPosition[0], cameraPosition[1], cameraPosition[2], 0.0, 0.0, 0.0, 0.0, 0.0, 1.0)

#GLUT callback functions
def handleKeyboardInput(key, x, y):
    global playerRotationAngle, playerPosition, isCheatModeActive, isGunFollowActive

    if key == b'w':  #Move forward
        dx = movementSpeed * cos(radians(playerRotationAngle))
        dy = movementSpeed * sin(radians(playerRotationAngle))
        newX, newY = playerPosition[0] + dx, playerPosition[1] + dy
        if -gridSize <= newX <= gridSize and -gridSize <= newY <= gridSize:
            playerPosition[0], playerPosition[1] = newX, newY

    elif key == b's':  #Move backward
        dx = movementSpeed * cos(radians(playerRotationAngle))
        dy = movementSpeed * sin(radians(playerRotationAngle))
        newX, newY = playerPosition[0] - dx, playerPosition[1] - dy
        if -gridSize <= newX <= gridSize and -gridSize <= newY <= gridSize:
            playerPosition[0], playerPosition[1] = newX, newY

    elif key == b'a':  #Rotate left
        playerRotationAngle += rotationSpeed

    elif key == b'd':  #Rotate right
        playerRotationAngle -= rotationSpeed

    elif key == b'c':  #cheat mode
        isCheatModeActive = not isCheatModeActive

    elif key == b'v':  #gun-follow(only in first-person + cheat mode)
        if isCheatModeActive and isFirstPersonMode:
            isGunFollowActive = not isGunFollowActive

    elif key == b'r':  #Reset game
        resetGameState()

def handleSpecialKeys(key, x, y):
    global cameraPosition
    if not isFirstPersonMode:
        if key == GLUT_KEY_UP:
            cameraPosition[2] += 10.0
        elif key == GLUT_KEY_DOWN:
            cameraPosition[2] -= 10.0
        elif key == GLUT_KEY_LEFT:
            angle = radians(-5.0)
            newX = cameraPosition[0] * cos(angle) - cameraPosition[1] * sin(angle)
            newY = cameraPosition[0] * sin(angle) + cameraPosition[1] * cos(angle)
            cameraPosition[0], cameraPosition[1] = newX, newY
        elif key == GLUT_KEY_RIGHT:
            angle = radians(5.0)
            newX = cameraPosition[0] * cos(angle) - cameraPosition[1] * sin(angle)
            newY = cameraPosition[0] * sin(angle) + cameraPosition[1] * cos(angle)
            cameraPosition[0], cameraPosition[1] = newX, newY

def handleMouseInput(button, state, x, y):
    #process mouse input for firing bullets and toggling camera mode
    if button == GLUT_LEFT_BUTTON and state == GLUT_DOWN:
        fireNewBullet()  
    elif button == GLUT_RIGHT_BUTTON and state == GLUT_DOWN:
        toggleCameraPerspective()

def idleFunction():
    updateGameState()
    glutPostRedisplay()

def displayFunction():
    glClear(GL_COLOR_BUFFER_BIT | GL_DEPTH_BUFFER_BIT)
    glLoadIdentity()
    glViewport(0, 0, windowWidth, windowHeight)

    configureCamera()

    #draw game world
    drawGameFloor()
    drawBoundaryWalls()

    #Draw game entities
    drawPlayerCharacter()
    drawEnemyCharacters()
    drawActiveBullets()

    #textmessages
    displayTextOnScreen(10, 770, f"Player Life Remaining: {playerLives}")
    displayTextOnScreen(10, 740, f"Game Score: {playerScore}")
    displayTextOnScreen(10, 710, f"Player Bullet Missed: {missedShotCount}")

    if isCheatModeActive:
        displayTextOnScreen(10, 680, "Cheat: ON (C to toggle)")
    if isFirstPersonMode and isCheatModeActive:
        displayTextOnScreen(10, 650, f"Gun Follow (V): {'ON' if isGunFollowActive else 'OFF'}")

    if isGameOver:
        displayTextOnScreen(420, 420, "GAME OVER")
        displayTextOnScreen(380, 390, "Press R to Restart")
    glutSwapBuffers()

#OpenGL initialization and main function
def initializeOpenGL():
    glClearColor(0.08, 0.08, 0.1, 1.0)
    glEnable(GL_DEPTH_TEST)

def main():
    glutInit()
    glutInitDisplayMode(GLUT_DOUBLE | GLUT_RGB | GLUT_DEPTH)
    glutInitWindowSize(windowWidth, windowHeight)
    glutInitWindowPosition(50, 50)
    glutCreateWindow(b"My Game Window")

    initializeOpenGL()
    resetGameState()  #initialize game state

    glutDisplayFunc(displayFunction)
    glutKeyboardFunc(handleKeyboardInput)
    glutSpecialFunc(handleSpecialKeys)
    glutMouseFunc(handleMouseInput)
    glutIdleFunc(idleFunction)

    glutMainLoop()

if __name__ == "__main__":
    main()