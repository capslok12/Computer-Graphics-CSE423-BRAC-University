#necessary system imports
import sys
import math
import random
import time
import numpy as np


#PyOpenGL imports
import OpenGL.GL as gl
import OpenGL.GLUT as glut
import OpenGL.GLU as glu


GROUND_SIZE = 600            # half-size, land is from -600 to +600
WINDOW_WIDTH = 1200
WINDOW_HEIGHT = 900


#Camera defaults
cam_pos = [0.0, 50.0, 400.0]
cam_yaw = 0.0               #left/right angle
cam_pitch = 20.0            #up/down angle
mouse_last_x = WINDOW_WIDTH // 2
mouse_last_y = WINDOW_HEIGHT // 2
mouse_sensitivity = 0.12


#sun,moon,stars in the sky
SUN_RADIUS = 30
MOON_RADIUS = 20
STAR_COUNT = 200


#Seasons: 1 Summer, 2 Rainy, 3 Winter
current_season = 1


#Player
player_height = 24 + 12             #body + half head
player_pos = [0.0, player_height / 2, 200.0]
player_speed_normal = 6.0
player_speed_fast = 12.0
player_speed_boosted = False
player_speed = player_speed_normal


#movement(WASD)
move_player_forward = False
move_player_backward = False
move_player_left = False
move_player_right = False


#camera mode
is_first_person = False


#Animation
player_facing = 0.0
walk_anim_phase = 0.0
walk_anim_speed = 0.18
last_time = time.time()


#Watering pot drawing and state
watering_pot_visible = False
watering_pot_fullness = 0            
watering_pot_pouring = False
pour_start_time = None
total_pour_time = 0.0                #up to 40 seconds (100%)


#Game states
trees_saved = 0
MAX_DEAD_TREES = 5
game_over = False
victory = False
status_message = ""
status_message_timer = 0
game_state = "Paused"                #Paused, Playing, Game Over, Victory


#falling leaves chain
falling_chain_active = False
falling_chain_paused = True
falling_chain_next_time = None
falling_chain_last_tree = None
FALLING_CHAIN_DELAY = 5.0


#Weather particles(raindrops/snowflakes)
raindrops = []
snowflakes = []


#Cheat mode toggles
cheat_unlimited_water = False     #Press C to toggle unlimited water
cheat_super_speed = False         #Press B to toggle super speed
cheat_light_all_trees = False     #Press L to instantly regrow all trees

#time Challenge
timer_total_seconds = 180         #total time for challenge (3 minutes here, change if needed)
timer_remaining = timer_total_seconds
timer_running = False             #starts false, becomes True when game starts

#random leaves falling

def clamp(v, lo, hi):
    return max(lo, min(hi, v))


def dist2d(ax, az, bx, bz):
    return ((ax - bx) ** 2 + (az - bz) ** 2) ** 0.5


def set_status(text):
    #Show a short status message on HUD for 2 seconds.
    global status_message, status_message_timer
    status_message = text
    status_message_timer = 0


def set_season(season_id):
    #Switch season and reset weather particles.
    global current_season, raindrops, snowflakes
    current_season = season_id
    raindrops = []
    snowflakes = []


class CelestialBodyManager:
    #Handles sun/moon, stars, and background sky color.
    def __init__(self):
        self.sun_position = 45.0    #degrees on a circle (0-360)
        self.is_day = True
        self.stars = [
            (random.uniform(-GROUND_SIZE, GROUND_SIZE),
             random.uniform(600, 900),
             random.uniform(-GROUND_SIZE, GROUND_SIZE))
            for _ in range(STAR_COUNT)
        ]


    def update_background_color(self):
        # Night sky darker. Rainy is grey-blue. Else clear sky blue.
        if not self.is_day:
            gl.glClearColor(0.05, 0.05, 0.15, 1.0)
        elif current_season == 2:
            gl.glClearColor(0.7, 0.7, 0.75, 1.0)
        else:
            gl.glClearColor(0.53, 0.81, 0.98, 1.0)


    def draw_sun_or_moon(self):
        #place sun/moon on a big circle in the sky
        angle = math.radians(self.sun_position)
        radius = 800.0
        x = math.cos(angle) * radius + 100.0
        y = math.sin(angle) * 400.0
        z = 0.0
        gl.glPushMatrix()
        gl.glTranslatef(x, y, z)
        if self.is_day:
            gl.glColor3f(1.0, 1.0, 0.0)
            glut.glutSolidSphere(SUN_RADIUS, 32, 32)
        else:
            gl.glColor3f(0.9, 0.9, 1.0)
            glut.glutSolidSphere(MOON_RADIUS, 32, 32)
        gl.glPopMatrix()


    def draw_stars(self):
        gl.glColor3f(1.0, 1.0, 1.0)
        gl.glPointSize(2.0)
        gl.glBegin(gl.GL_POINTS)
        for x, y, z in self.stars:
            gl.glVertex3f(x, y, z)
        gl.glEnd()


    def update_and_draw(self):
        #Day when angle in [0,180), night otherwise (simple rule)
        self.is_day = (0 <= (self.sun_position % 360.0) < 180.0)
        self.update_background_color()
        self.draw_sun_or_moon()
        if not self.is_day:
            self.draw_stars()


celestial_manager = CelestialBodyManager()


def draw_ground():
    #Draws a big quad as ground. White in winter.
    if current_season == 3:
        gl.glColor3f(1.0, 1.0, 1.0)
    else:
        gl.glColor3f(0.0, 0.8, 0.0)
    gl.glBegin(gl.GL_QUADS)
    gl.glVertex3f(-GROUND_SIZE, 0, -GROUND_SIZE)
    gl.glVertex3f( GROUND_SIZE, 0, -GROUND_SIZE)
    gl.glVertex3f( GROUND_SIZE, 0,  GROUND_SIZE)
    gl.glVertex3f(-GROUND_SIZE, 0,  GROUND_SIZE)
    gl.glEnd()


def is_too_close_to_pond(x, z):
    #Stop the player from walking into the pond.
    #we can adjust these values to match our pond's position and size
    pond_x, pond_z = -200, 0   # center of pond
    pond_radius = 60.0        # pond size (make bigger/smaller if needed)


    dx = x - pond_x
    dz = z - pond_z
    distance_sq = dx * dx + dz * dz


    return distance_sq < (pond_radius * pond_radius)


class GrassBlade:
    #One grass line that can bend a bit (wind sway).
    def __init__(self, x, z, height, width, color):
        self.x = x
        self.z = z
        self.height = height
        self.width = width
        self.color = color
        self.bend = 0.0


    def draw(self):
        gl.glColor3f(*self.color)
        gl.glBegin(gl.GL_LINES)
        gl.glVertex3f(self.x, 0, self.z)
        gl.glVertex3f(self.x + self.bend, self.height, self.z)
        gl.glEnd()


    def update(self, wind_strength, wind_dir):
        self.bend += wind_strength * wind_dir
        self.bend += random.uniform(-0.5, 0.5)   
        self.bend = clamp(self.bend, -self.height * 0.5, self.height * 0.5)


class GrassField:
    #Many grass blades scattered. Avoids the pond area.
    def __init__(self, blade_count=4000):
        self.blades = []
        self.wind_strength = 0.0
        self.wind_direction = 0.0
        self.initialize_blades(blade_count)


    def initialize_blades(self, blade_count=4000):
        self.blades = []
        for _ in range(blade_count):
            x = random.randint(-GROUND_SIZE, GROUND_SIZE)
            z = random.randint(-GROUND_SIZE, GROUND_SIZE)
            #skip near pond
            if is_too_close_to_pond(x, z):
                continue
            height = 18
            width = random.randint(10, 30)
            green = random.uniform(0.4, 1.0)
            color = (0.0, green, 0.0)
            self.blades.append(GrassBlade(x, z, height, width, color))


    def update_and_draw(self):
        for b in self.blades:
            b.update(self.wind_strength, self.wind_direction)
            b.draw()
        #wind fades each frame
        self.wind_strength *= 0.5


grass_field = GrassField(4000)


def draw_pond():
    #Blue cylinder-like pond at (-200, 0).
    pond_radius = 60
    pond_height = 8
    gl.glColor3f(0.0, 0.5, 1.0)
    gl.glPushMatrix()
    gl.glTranslatef(-200, 0, 0)
    gl.glRotatef(-90, 1, 0, 0)
    quad = glu.gluNewQuadric()
    glu.gluCylinder(quad, pond_radius, pond_radius, pond_height, 40, 1)
    glu.gluDisk(quad, 0, pond_radius, 40, 1)  #top
    gl.glTranslatef(0, 0, pond_height)
    glu.gluDisk(quad, 0, pond_radius, 40, 1)  #bottom
    gl.glPopMatrix()


def draw_minecraft_player(x, y, z, facing):
    head_size = 8
    body_w, body_h, body_d = 6, 12, 4
    arm_w, arm_h, arm_d = 2.5, 10, 2.5
    leg_w, leg_h, leg_d = 2.5, 10, 2.5
    global walk_anim_phase
    swing = math.sin(walk_anim_phase) * 30.0


    gl.glPushMatrix()
    gl.glTranslatef(x, y, z)
    gl.glRotatef(facing, 0, 1, 0)


    #Head (black)
    gl.glColor3f(0.0, 0.0, 0.0)
    gl.glPushMatrix()
    gl.glTranslatef(0, body_h + head_size / 2, 0)
    glut.glutSolidCube(head_size)
    gl.glPopMatrix()


    #Body (red)
    gl.glColor3f(1.0, 0.0, 0.0)
    gl.glPushMatrix()
    gl.glTranslatef(0, body_h / 2, 0)
    gl.glScalef(body_w, body_h, body_d)
    glut.glutSolidCube(1)
    gl.glPopMatrix()


    #Left Arm (brown)
    gl.glColor3f(0.55, 0.27, 0.07)
    gl.glPushMatrix()
    gl.glTranslatef(-(body_w/2 + arm_w/2), body_h - arm_h/2, 0)
    gl.glRotatef(swing, 1, 0, 0)
    gl.glScalef(arm_w, arm_h, arm_d)
    glut.glutSolidCube(1)
    gl.glPopMatrix()


    #Right Arm (brown)
    gl.glPushMatrix()
    gl.glTranslatef((body_w/2 + arm_w/2), body_h - arm_h/2, 0)
    gl.glRotatef(-swing, 1, 0, 0)
    gl.glScalef(arm_w, arm_h, arm_d)
    glut.glutSolidCube(1)
    gl.glPopMatrix()


    #Left Leg (black)
    gl.glColor3f(0.0, 0.0, 0.0)
    gl.glPushMatrix()
    gl.glTranslatef(-body_w/6, -leg_h/2, 0)
    gl.glRotatef(-swing, 1, 0, 0)
    gl.glScalef(leg_w, leg_h, leg_d)
    glut.glutSolidCube(1)
    gl.glPopMatrix()


    #Right Leg (black)
    gl.glPushMatrix()
    gl.glTranslatef(body_w/6, -leg_h/2, 0)
    gl.glRotatef(swing, 1, 0, 0)
    gl.glScalef(leg_w, leg_h, leg_d)
    glut.glutSolidCube(1)
    gl.glPopMatrix()


    gl.glPopMatrix()

#weather particles: raindrops and snowflakes
class Raindrop:
    def __init__(self):
        self.x = random.uniform(-GROUND_SIZE, GROUND_SIZE)
        self.y = random.uniform(200, 400)
        self.z = random.uniform(-GROUND_SIZE, GROUND_SIZE)
        self.speed = 8.0
    def update(self):
        self.y -= self.speed
        return self.y > 0


def draw_rain(raindrops):
    gl.glColor3f(0.5, 0.5, 1.0)
    gl.glBegin(gl.GL_LINES)
    for d in raindrops:
        gl.glVertex3f(d.x, d.y, d.z)
        gl.glVertex3f(d.x, d.y - 15, d.z)
    gl.glEnd()


class Snowflake:
    def __init__(self):
        self.x = random.uniform(-GROUND_SIZE, GROUND_SIZE)
        self.y = random.uniform(200, 400)
        self.z = random.uniform(-GROUND_SIZE, GROUND_SIZE)
        self.speed = random.uniform(2.0, 4.0)
    def update(self):
        self.y -= self.speed
        if self.y < 0:
            self.x = random.uniform(-GROUND_SIZE, GROUND_SIZE)
            self.y = random.uniform(200, 400)
            self.z = random.uniform(-GROUND_SIZE, GROUND_SIZE)
            self.speed = random.uniform(2.0, 4.0)
        return True


def draw_snow(snowflakes):
    gl.glColor3f(1.0, 1.0, 1.0)
    gl.glPointSize(3.0)
    gl.glBegin(gl.GL_POINTS)
    for f in snowflakes:
        gl.glVertex3f(f.x, f.y, f.z)
    gl.glEnd()

#leaves falling
class Leaf:
    def __init__(self, x, y, z):
        self.x = x; self.y = y; self.z = z
        self.speed = 2.0
        self.swing = random.uniform(-1.0, 1.0)
        if current_season == 3:
            self.color = [1.0, 1.0, 1.0]
        else:
            self.color = [0.0, 0.4, 0.0]


    def update(self):
        self.y -= self.speed
        self.x += math.sin(self.y / 20.0) * self.swing
        return self.y > 0


def draw_falling_leaves(leaves):
    for leaf in leaves:
        gl.glColor3f(*leaf.color)
        gl.glPushMatrix()
        gl.glTranslatef(leaf.x, leaf.y, leaf.z)
        glut.glutSolidSphere(5, 8, 8)
        gl.glPopMatrix()

#butterflies and birds
class Butterfly:
    def __init__(self):
        #start near trees or flowers
        self.x = random.uniform(-GROUND_SIZE * 0.8, GROUND_SIZE * 0.8)
        self.y = random.uniform(20, 100)
        self.z = random.uniform(-GROUND_SIZE * 0.8, GROUND_SIZE * 0.8)
       
        #flight parameters
        self.speed = random.uniform(0.5, 1.5)
        self.wing_flap_speed = random.uniform(5, 10)
        self.wing_angle = 0
        self.direction = [random.uniform(-1, 1), random.uniform(-0.5, 0.5), random.uniform(-1, 1)]
        #Normalize direction
        norm = (self.direction[0]**2 + self.direction[1]**2 + self.direction[2]**2) ** 0.5
        self.direction = [d/norm for d in self.direction]
       
        #Color (bright and colorful)
        self.color = [
            random.uniform(0.7, 1.0),  # R
            random.uniform(0.5, 1.0),  # G
            random.uniform(0.2, 0.8)   # B
        ]
       
        #Size and animation
        self.size = random.uniform(3, 6)
        self.target_change_time = 0
        self.change_interval = random.uniform(3, 8)


    def update(self, delta_time):
        #Update wing flapping
        self.wing_angle += self.wing_flap_speed * delta_time
       
        #Move in current direction
        self.x += self.direction[0] * self.speed * delta_time * 10
        self.y += self.direction[1] * self.speed * delta_time * 10
        self.z += self.direction[2] * self.speed * delta_time * 10
       
        #occasionally change direction
        self.target_change_time += delta_time
        if self.target_change_time > self.change_interval:
            self.direction = [random.uniform(-1, 1), random.uniform(-0.5, 0.5), random.uniform(-1, 1)]
            norm = (self.direction[0]**2 + self.direction[1]**2 + self.direction[2]**2) ** 0.5
            self.direction = [d/norm for d in self.direction]
            self.target_change_time = 0
            self.change_interval = random.uniform(3, 8)
       
        #Boundary checking - stay within the game area
        if abs(self.x) > GROUND_SIZE * 0.9:
            self.direction[0] *= -1
            self.x = clamp(self.x, -GROUND_SIZE * 0.9, GROUND_SIZE * 0.9)
       
        if self.y < 10 or self.y > 150:
            self.direction[1] *= -1
            self.y = clamp(self.y, 10, 150)
           
        if abs(self.z) > GROUND_SIZE * 0.9:
            self.direction[2] *= -1
            self.z = clamp(self.z, -GROUND_SIZE * 0.9, GROUND_SIZE * 0.9)


    def draw(self):
        gl.glPushMatrix()
        gl.glTranslatef(self.x, self.y, self.z)
       
        #body
        gl.glColor3f(0.3, 0.3, 0.3)
        glut.glutSolidSphere(self.size * 0.3, 8, 8)
       
        #Wings (flapping animation)
        wing_angle = math.sin(self.wing_angle) * 45
       
        #Right wing
        gl.glPushMatrix()
        gl.glRotatef(wing_angle, 0, 1, 0)
        gl.glColor3f(*self.color)
        gl.glScalef(1.5, 0.1, 1)
        glut.glutSolidSphere(self.size, 8, 8)
        gl.glPopMatrix()
       
        #Left wing
        gl.glPushMatrix()
        gl.glRotatef(-wing_angle, 0, 1, 0)
        gl.glColor3f(*self.color)
        gl.glScalef(1.5, 0.1, 1)
        glut.glutSolidSphere(self.size, 8, 8)
        gl.glPopMatrix()
       
        gl.glPopMatrix()




class Bird:
    def __init__(self):
        #start high in the sky
        self.x = random.uniform(-GROUND_SIZE, GROUND_SIZE)
        self.y = random.uniform(200, 400)
        self.z = random.uniform(-GROUND_SIZE, GROUND_SIZE)
       
        #Flight parameters
        self.speed = random.uniform(2, 5)
        self.wing_flap_speed = random.uniform(3, 6)
        self.wing_angle = 0
        self.direction = [random.uniform(-1, 1), random.uniform(-0.2, 0.2), random.uniform(-1, 1)]
        #normalize direction
        norm = (self.direction[0]**2 + self.direction[1]**2 + self.direction[2]**2) ** 0.5
        self.direction = [d/norm for d in self.direction]
       
        #Color (mostly neutral colors)
        color_choice = random.choice([
            [0.3, 0.3, 0.3],  #Gray
            [0.6, 0.4, 0.2],  #Brown
            [0.2, 0.2, 0.5],  #Blue-gray
            [0.8, 0.6, 0.2]   #Goldfinch
        ])
        self.color = color_choice
       
        #size and animation
        self.size = random.uniform(8, 15)
        self.target_change_time = 0
        self.change_interval = random.uniform(5, 15)


    def update(self, delta_time):
        #update wing flapping
        self.wing_angle += self.wing_flap_speed * delta_time
       
        #move in current direction
        self.x += self.direction[0] * self.speed * delta_time * 10
        self.y += self.direction[1] * self.speed * delta_time * 10
        self.z += self.direction[2] * self.speed * delta_time * 10
       
        #occasionally change direction
        self.target_change_time += delta_time
        if self.target_change_time > self.change_interval:
            self.direction = [random.uniform(-1, 1), random.uniform(-0.2, 0.2), random.uniform(-1, 1)]
            norm = (self.direction[0]**2 + self.direction[1]**2 + self.direction[2]**2) ** 0.5
            self.direction = [d/norm for d in self.direction]
            self.target_change_time = 0
            self.change_interval = random.uniform(5, 15)
       
        #Boundary checking - if bird flies too far, reset its position
        if (abs(self.x) > GROUND_SIZE * 1.5 or
            self.y < 150 or self.y > 500 or
            abs(self.z) > GROUND_SIZE * 1.5):
            self.x = random.uniform(-GROUND_SIZE, GROUND_SIZE)
            self.y = random.uniform(200, 400)
            self.z = random.uniform(-GROUND_SIZE, GROUND_SIZE)
            self.direction = [random.uniform(-1, 1), random.uniform(-0.2, 0.2), random.uniform(-1, 1)]
            norm = (self.direction[0]**2 + self.direction[1]**2 + self.direction[2]**2) ** 0.5
            self.direction = [d/norm for d in self.direction]


    def draw(self):
        gl.glPushMatrix()
        gl.glTranslatef(self.x, self.y, self.z)
       
        #calculate rotation to face direction of movement
        forward_angle = math.degrees(math.atan2(self.direction[0], self.direction[2]))
        gl.glRotatef(forward_angle, 0, 1, 0)
       
        #body
        gl.glColor3f(*self.color)
        gl.glPushMatrix()
        gl.glScalef(1, 0.7, 1.5)
        glut.glutSolidSphere(self.size * 0.5, 10, 10)
        gl.glPopMatrix()
       
        #head
        gl.glPushMatrix()
        gl.glTranslatef(0, 0, self.size * 0.7)
        glut.glutSolidSphere(self.size * 0.3, 10, 10)
       
        #beak (using a pyramid instead of cone)
        gl.glColor3f(1.0, 0.6, 0.0)
        gl.glTranslatef(0, 0, self.size * 0.15)
        gl.glRotatef(90, 0, 1, 0)
        #use a pyramid instead of cone
        gl.glBegin(gl.GL_TRIANGLES)
        #pyramid base
        gl.glVertex3f(0, 0, 0)
        gl.glVertex3f(self.size * 0.1, -self.size * 0.1, self.size * 0.3)
        gl.glVertex3f(-self.size * 0.1, -self.size * 0.1, self.size * 0.3)
        #pyramid sides
        gl.glVertex3f(0, 0, 0)
        gl.glVertex3f(self.size * 0.1, self.size * 0.1, self.size * 0.3)
        gl.glVertex3f(self.size * 0.1, -self.size * 0.1, self.size * 0.3)
        gl.glVertex3f(0, 0, 0)
        gl.glVertex3f(-self.size * 0.1, self.size * 0.1, self.size * 0.3)
        gl.glVertex3f(-self.size * 0.1, -self.size * 0.1, self.size * 0.3)
        gl.glEnd()
        gl.glPopMatrix()
       
        #wings (flapping animation)
        wing_angle = math.sin(self.wing_angle) * 30 + 10
       
        #Right wing
        gl.glPushMatrix()
        gl.glTranslatef(self.size * 0.4, 0, 0)
        gl.glRotatef(wing_angle, 0, 0, 1)
        gl.glColor3f(*self.color)
        gl.glScalef(2, 0.1, 1)
        glut.glutSolidSphere(self.size * 0.5, 8, 8)
        gl.glPopMatrix()
       
        #left wing
        gl.glPushMatrix()
        gl.glTranslatef(-self.size * 0.4, 0, 0)
        gl.glRotatef(-wing_angle, 0, 0, 1)
        gl.glColor3f(*self.color)
        gl.glScalef(2, 0.1, 1)
        glut.glutSolidSphere(self.size * 0.5, 8, 8)
        gl.glPopMatrix()
       
        #tails
        gl.glPushMatrix()
        gl.glTranslatef(0, 0, -self.size * 0.6)
        gl.glColor3f(*self.color)
        gl.glScalef(1, 0.1, 0.7)
        glut.glutSolidSphere(self.size * 0.3, 8, 8)
        gl.glPopMatrix()
       
        gl.glPopMatrix()




#Create butterflies and birds
butterflies = [Butterfly() for _ in range(10)]  # 10 butterflies
birds = [Bird() for _ in range(5)]              # 5 birds


def update_butterflies_and_birds(delta_time):
    for butterfly in butterflies:
        butterfly.update(delta_time)
    for bird in birds:
        bird.update(delta_time)


def draw_butterflies_and_birds():
    for butterfly in butterflies:
        butterfly.draw()
    for bird in birds:
        bird.draw()

#trees that can lose leaves, be watered, and regrow
class Tree:
    def __init__(self, x, z, size=1.0):
        self.x = x
        self.z = z
        self.size = size
        self.has_leaves = True
        self.leaves_regrow_progress = 0.0
        self.regrow_start_time = None


        self.leaves_falling = False
        self.leaves_falling_start_time = None
        self.falling_leaves = []


        self.pouring = False
        self.pour_start_time = None
        self.pouring_duration = 0.0
        self.pour_accumulated = 0.0   #important: must reach ≥ 5s to trigger regrow


    def reset(self):
        self.has_leaves = True
        self.leaves_regrow_progress = 0.0
        self.regrow_start_time = None
        self.leaves_falling = False
        self.leaves_falling_start_time = None
        self.falling_leaves = []
        self.pouring = False
        self.pour_start_time = None
        self.pouring_duration = 0.0
        self.pour_accumulated = 0.0


    def _spawn_falling_leaf(self):
        block_size = 32 * self.size
        trunk_height = 6 * block_size
        top_y = 0 + trunk_height
        canopy_half = 5 * block_size
        lx = self.x + random.uniform(-canopy_half, canopy_half)
        lz = self.z + random.uniform(-canopy_half, canopy_half)
        ly = top_y
        self.falling_leaves.append(Leaf(lx, ly, lz))


    def update(self):
        #falling leaves phase lasts 10s, then leaves disappear
        if self.leaves_falling:
            if self.leaves_falling_start_time is None:
                self.leaves_falling_start_time = time.time()
            if time.time() - self.leaves_falling_start_time >= 10.0:
                self.leaves_falling = False
                self.falling_leaves.clear()
                self.leaves_falling_start_time = None
                self.has_leaves = False
                self.leaves_regrow_progress = 0.0
            else:
                #keep spawning some leaves until they hit ground
                if len(self.falling_leaves) < 30:
                    self._spawn_falling_leaf()
                self.falling_leaves[:] = [lf for lf in self.falling_leaves if lf.update()]
        else:
            self.falling_leaves.clear()
            self.leaves_falling_start_time = None


        #if being poured on, track time. Cap one continuous session at 20s.
        if self.pouring:
            now = time.time()
            if self.pour_start_time is None:
                self.pour_start_time = now
            delta = now - self.pour_start_time
            self.pouring_duration = delta
            #we accumulate total for regrow trigger
            self.pour_accumulated += delta
            self.pour_start_time = now


            #stop long pour session after 20s (safety)
            if self.pouring_duration >= 20.0:
                self.pouring = False
                self.pour_start_time = None


            #Start regrow when we have at least 5s of pouring and tree is leafless
            if (not self.has_leaves) and (self.regrow_start_time is None) and (self.pour_accumulated >= 5.0):
                self.regrow_start_time = time.time()


        else:
            #if not pouring this frame, do not reset accumulated entirely
            self.pour_start_time = None


        #regrow phase over 10 seconds until full
        if self.regrow_start_time is not None:
            elapsed = time.time() - self.regrow_start_time
            self.leaves_regrow_progress = clamp(elapsed / 10.0, 0.0, 1.0)
            if self.leaves_regrow_progress >= 1.0:
                self.regrow_start_time = None
                self.has_leaves = True
                self.pour_accumulated = 0.0  #reset for next time


    def draw(self):
        draw_minecraft_tree(self.x, 0, self.z, self.size, self.has_leaves, self.leaves_regrow_progress)
        if self.leaves_falling:
            draw_falling_leaves(self.falling_leaves)


def draw_minecraft_tree(x, y, z, size=1.0, has_leaves=True, leaves_regrow_progress=1.0):
    #Trunk (cylinder)
    gl.glColor3f(0.55, 0.27, 0.07)
    gl.glPushMatrix()
    gl.glTranslatef(x, y, z)
    gl.glScalef(size, size, size)
    gl.glRotatef(-90, 1, 0, 0)
    quad = glu.gluNewQuadric()
    trunk_height = 6 * 32
    trunk_radius = 16
    glu.gluCylinder(quad, trunk_radius, trunk_radius * 0.8, trunk_height, 16, 1)
    gl.glPopMatrix()


    block_size = 32 * size
    progress = leaves_regrow_progress if not has_leaves else 1.0


    if has_leaves or progress > 0.0:
        #green leaves in summer/rain, white in winter
        if current_season == 3:
            gl.glColor3f(1.0, 1.0, 1.0)
        else:
            gl.glColor3f(0.0, 0.4, 0.0)
        #progressively show layers by progress thresholds
        thresholds = [
            (0.20, 5), (0.40, 4), (0.60, 3), (0.80, 2), (0.95, 1), (1.00, 0)
        ]
        ly = y + 6 * block_size
        for thr, half in thresholds:
            if progress >= thr:
                for dx in range(-half, half+1):
                    for dz in range(-half, half+1):
                        gl.glPushMatrix()
                        gl.glTranslatef(x + dx * block_size, ly, z + dz * block_size)
                        glut.glutSolidCube(block_size)
                        gl.glPopMatrix()
                ly += block_size


#Place trees
main_tree = Tree(0, 0, 1.0)
other_trees = []
side_offset = GROUND_SIZE - 80
for tx, tz in [(-side_offset, 0), (side_offset, 0), (0, side_offset), (0, -side_offset)]:
    other_trees.append(Tree(tx, tz, random.uniform(0.5, 0.95)))

#watering pot in hand
def draw_player_hand():
    if not watering_pot_visible:
        return
    gl.glMatrixMode(gl.GL_PROJECTION)
    gl.glPushMatrix()
    gl.glLoadIdentity()
    glu.gluPerspective(60, WINDOW_WIDTH / float(WINDOW_HEIGHT), 1, 2000)
    gl.glMatrixMode(gl.GL_MODELVIEW)
    gl.glPushMatrix()
    gl.glLoadIdentity()
    gl.glTranslatef(0.7, -0.7, -2.0)
    gl.glRotatef(30, 1, 0, 0)
    gl.glRotatef(20, 0, 1, 0)


    #pot body (blue cylinder)
    gl.glColor3f(0.2, 0.2, 1.0)
    gl.glPushMatrix()
    gl.glScalef(1, 1.5, 1)
    quad = glu.gluNewQuadric()
    glu.gluCylinder(quad, 0.12, 0.12, 0.25, 16, 1)
    gl.glPopMatrix()


    #handle
    gl.glColor3f(0.7, 0.7, 0.7)
    gl.glPushMatrix()
    gl.glTranslatef(0.12, 0.1, 0)
    gl.glRotatef(90, 0, 1, 0)
    glut.glutSolidTorus(0.025, 0.07, 8, 12)
    gl.glPopMatrix()


    gl.glPopMatrix()
    gl.glMatrixMode(gl.GL_PROJECTION)
    gl.glPopMatrix()
    gl.glMatrixMode(gl.GL_MODELVIEW)


def draw_water_pour():
    #3D blue lines from player's right hand to nearest tree if pouring
    if not watering_pot_pouring:
        return


    #nearest tree to player
    nearest = min([main_tree] + other_trees,
                  key=lambda t: dist2d(player_pos[0], player_pos[2], t.x, t.z))


    #from player's right hand position to spot in front, then to tree base
    hand_x = player_pos[0] + 12 * math.sin(math.radians(player_facing))
    hand_y = player_pos[1] + 18
    hand_z = player_pos[2] - 12 * math.cos(math.radians(player_facing))


    spot_dist = 40
    spot_x = player_pos[0] + spot_dist * math.sin(math.radians(player_facing))
    spot_y = 0
    spot_z = player_pos[2] - spot_dist * math.cos(math.radians(player_facing))


    tree_x, tree_y, tree_z = nearest.x, 0.0, nearest.z


    gl.glColor3f(0.2, 0.5, 1.0)
    gl.glLineWidth(4)
    gl.glBegin(gl.GL_LINES)
    for _ in range(3):
        sx = spot_x + random.uniform(-5, 5)
        sz = spot_z + random.uniform(-5, 5)
        gl.glVertex3f(hand_x, hand_y, hand_z)
        gl.glVertex3f(sx, 0, sz)
        gl.glVertex3f(sx, 0, sz)
        gl.glVertex3f(tree_x + random.uniform(-10, 10), 0, tree_z + random.uniform(-10, 10))
    gl.glEnd()
    gl.glLineWidth(1)


def draw_water_pot_ui():
    if not watering_pot_visible:
        return
    gl.glMatrixMode(gl.GL_PROJECTION)
    gl.glPushMatrix()
    gl.glLoadIdentity()
    gl.glOrtho(0, WINDOW_WIDTH, 0, WINDOW_HEIGHT, -1, 1)
    gl.glMatrixMode(gl.GL_MODELVIEW)
    gl.glPushMatrix()
    gl.glLoadIdentity()


    cx, cy, r = WINDOW_WIDTH - 60, 80, 30


    #Pot body
    gl.glColor3f(0.75, 0.75, 0.75)
    gl.glBegin(gl.GL_POLYGON)
    for i in range(32):
        angle = 2 * math.pi * i / 32
        gl.glVertex2f(cx + r * math.cos(angle), cy + r * 0.7 * math.sin(angle))
    gl.glEnd()


    #Pot base
    gl.glColor3f(0.6, 0.6, 0.6)
    gl.glBegin(gl.GL_POLYGON)
    for i in range(32):
        angle = 2 * math.pi * i / 32
        gl.glVertex2f(cx + r * 0.9 * math.cos(angle), cy - 18 + 6 * math.sin(angle))
    gl.glEnd()


    #Handle
    gl.glColor3f(0.7, 0.7, 0.7)
    gl.glBegin(gl.GL_LINE_STRIP)
    for i in range(17):
        angle = math.pi * i / 16
        gl.glVertex2f(cx + (r + 12) * math.cos(angle), cy + (r + 12) * math.sin(angle))
    gl.glEnd()


    #spout
    gl.glColor3f(0.7, 0.7, 0.7)
    gl.glBegin(gl.GL_POLYGON)
    for i in range(6):
        angle = math.pi/4 + math.pi/8 * i
        gl.glVertex2f(cx + r * 0.9 * math.cos(angle) + 18, cy + r * 0.2 * math.sin(angle) - 5)
    gl.glEnd()


    #blue fill (inside)
    fill_ratio = watering_pot_fullness / 100.0
    if fill_ratio > 0.0:
        gl.glColor3f(0.2, 0.5, 1.0)
        gl.glBegin(gl.GL_POLYGON)
        for i in range(32):
            angle = 2 * math.pi * i / 32
            gl.glVertex2f(
                cx + (r - 6) * math.cos(angle),
                cy + (r - 10) * fill_ratio * math.sin(angle) - (1 - fill_ratio) * 18
            )
        gl.glEnd()


    #Border
    gl.glColor3f(0.3, 0.3, 0.3)
    gl.glLineWidth(2)
    gl.glBegin(gl.GL_LINE_LOOP)
    for i in range(32):
        angle = 2 * math.pi * i / 32
        gl.glVertex2f(cx + r * math.cos(angle), cy + r * 0.7 * math.sin(angle))
    gl.glEnd()
    gl.glLineWidth(1)


    #Text
    gl.glColor3f(1, 1, 1)
    gl.glRasterPos2f(cx - 18, cy - 45)
    status = b"full" if watering_pot_fullness > 0 else b"empty"
    for c in status:
        glut.glutBitmapCharacter(glut.GLUT_BITMAP_HELVETICA_18, c)


    gl.glPopMatrix()
    gl.glMatrixMode(gl.GL_PROJECTION)
    gl.glPopMatrix()
    gl.glMatrixMode(gl.GL_MODELVIEW)


#HUD: score, water %, game state
def draw_score_status():
    dead_count = sum(1 for t in [main_tree] + other_trees if (not t.has_leaves and t.leaves_regrow_progress == 0.0))


    gl.glMatrixMode(gl.GL_PROJECTION)
    gl.glPushMatrix()
    gl.glLoadIdentity()
    gl.glOrtho(0, WINDOW_WIDTH, 0, WINDOW_HEIGHT, -1, 1)
    gl.glMatrixMode(gl.GL_MODELVIEW)
    gl.glPushMatrix()
    gl.glLoadIdentity()


    gl.glColor3f(1, 1, 1)


    #Dead trees
    gl.glRasterPos2f(WINDOW_WIDTH - 320, WINDOW_HEIGHT - 40)
    msg = (f"{dead_count} Tree{'s' if dead_count != 1 else ''} Have died").encode()
    for c in msg:
        glut.glutBitmapCharacter(glut.GLUT_BITMAP_HELVETICA_18, c)


    #saved trees
    gl.glRasterPos2f(WINDOW_WIDTH - 320, WINDOW_HEIGHT - 70)
    msg2 = f"Trees Saved: {trees_saved}".encode()
    for c in msg2:
        glut.glutBitmapCharacter(glut.GLUT_BITMAP_HELVETICA_18, c)


    #Water percent
    percent = int(100 * max(0.0, 1.0 - total_pour_time / 40.0))
    gl.glRasterPos2f(WINDOW_WIDTH - 320, WINDOW_HEIGHT - 100)
    msg3 = f"Water: {percent}%".encode()
    for c in msg3:
        glut.glutBitmapCharacter(glut.GLUT_BITMAP_HELVETICA_18, c)


    #status message (short timed text)
    if status_message:
        gl.glRasterPos2f(WINDOW_WIDTH - 320, WINDOW_HEIGHT - 130)
        for c in status_message.encode():
            glut.glutBitmapCharacter(glut.GLUT_BITMAP_HELVETICA_18, c)


    #game state
    gl.glColor3f(1, 1, 0)
    gl.glRasterPos2f(WINDOW_WIDTH - 320, WINDOW_HEIGHT - 160)
    msg4 = f"Game State: {game_state}".encode()
    for c in msg4:
        glut.glutBitmapCharacter(glut.GLUT_BITMAP_HELVETICA_18, c)

        #countdown timer
    minutes = int(timer_remaining // 60)
    seconds = int(timer_remaining % 60)
    gl.glColor3f(1, 1, 1)
    gl.glRasterPos2f(WINDOW_WIDTH - 320, WINDOW_HEIGHT - 190)
    msg5 = f"Time Left: {minutes:02d}:{seconds:02d}".encode()
    for c in msg5:
        glut.glutBitmapCharacter(glut.GLUT_BITMAP_HELVETICA_18, c)

    gl.glPopMatrix()
    gl.glMatrixMode(gl.GL_PROJECTION)
    gl.glPopMatrix()
    gl.glMatrixMode(gl.GL_MODELVIEW)


def draw_game_over():
    gl.glMatrixMode(gl.GL_PROJECTION)
    gl.glPushMatrix()
    gl.glLoadIdentity()
    gl.glOrtho(0, WINDOW_WIDTH, 0, WINDOW_HEIGHT, -1, 1)
    gl.glMatrixMode(gl.GL_MODELVIEW)
    gl.glPushMatrix()
    gl.glLoadIdentity()
    gl.glColor3f(1, 0, 0)
    gl.glRasterPos2f(WINDOW_WIDTH//2 - 120, WINDOW_HEIGHT//2)
    for c in b"GAME OVER":
        glut.glutBitmapCharacter(glut.GLUT_BITMAP_TIMES_ROMAN_24, c)
    gl.glPopMatrix()
    gl.glMatrixMode(gl.GL_PROJECTION)
    gl.glPopMatrix()
    gl.glMatrixMode(gl.GL_MODELVIEW)


def draw_victory():
    gl.glMatrixMode(gl.GL_PROJECTION)
    gl.glPushMatrix()
    gl.glLoadIdentity()
    gl.glOrtho(0, WINDOW_WIDTH, 0, WINDOW_HEIGHT, -1, 1)
    gl.glMatrixMode(gl.GL_MODELVIEW)
    gl.glPushMatrix()
    gl.glLoadIdentity()
    gl.glColor3f(0, 1, 0)
    gl.glRasterPos2f(WINDOW_WIDTH//2 - 100, WINDOW_HEIGHT//2 + 30)
    for c in b"VICTORY!":
        glut.glutBitmapCharacter(glut.GLUT_BITMAP_TIMES_ROMAN_24, c)
    gl.glRasterPos2f(WINDOW_WIDTH//2 - 200, WINDOW_HEIGHT//2 - 30)
    msg = f"You saved {trees_saved} trees!".encode()
    for c in msg:
        glut.glutBitmapCharacter(glut.GLUT_BITMAP_HELVETICA_18, c)
    gl.glPopMatrix()
    gl.glMatrixMode(gl.GL_PROJECTION)
    gl.glPopMatrix()
    gl.glMatrixMode(gl.GL_MODELVIEW)

#collision detection
def player_collides_tree(px, pz):
    for t in [main_tree] + other_trees:
        trunk_r = 12 * t.size
        if abs(px - t.x) < trunk_r + 4 and abs(pz - t.z) < trunk_r + 4:
            return True
    return False


def player_collides_pond(px, pz):
    pond_x, pond_z, pond_r = -200, 0, 60
    return dist2d(px, pz, pond_x, pond_z) < (pond_r + 6)


#camera position
def get_camera_pos():
    if is_first_person:
        head_height = 24
        cam_y = max(player_pos[1] + head_height, 10)
        return [player_pos[0], cam_y, player_pos[2]]
    else:
        cam_distance = 120.0
        yaw_rad = math.radians(cam_yaw)
        pitch_rad = math.radians(cam_pitch)
        cx = player_pos[0] - cam_distance * math.sin(yaw_rad) * math.cos(-pitch_rad)
        cy = player_pos[1] + 24 + cam_distance * math.sin(-pitch_rad)
        cz = player_pos[2] + cam_distance * math.cos(yaw_rad) * math.cos(-pitch_rad)
        cy = max(cy, 10)
        return [cx, cy, cz]

#falling tree chain reaction
def start_random_tree_falling():
    global falling_chain_active, falling_chain_next_time, falling_chain_last_tree, falling_chain_paused, game_state
    candidates = [t for t in [main_tree] + other_trees if t.has_leaves and not t.leaves_falling]
    if candidates:
        tree = random.choice(candidates)
        tree.leaves_falling = True
        falling_chain_active = True
        falling_chain_last_tree = tree
        falling_chain_next_time = None
        falling_chain_paused = False
        game_state = "Playing"
        set_status("Tree decay started! Water trees to save them.")


def continue_falling_chain():
    #When one tree finishes losing leaves, start the next after delay
    global falling_chain_active, falling_chain_next_time, falling_chain_last_tree
    if not falling_chain_active or falling_chain_paused:
        return
    t = falling_chain_last_tree
    if t and (not t.has_leaves) and (not t.leaves_falling):
        if falling_chain_next_time is None:
            falling_chain_next_time = time.time() + FALLING_CHAIN_DELAY
        elif time.time() >= falling_chain_next_time:
            candidates = [tr for tr in [main_tree] + other_trees if tr.has_leaves and not tr.leaves_falling]
            if candidates:
                nxt = random.choice(candidates)
                nxt.leaves_falling = True
                falling_chain_last_tree = nxt
                falling_chain_next_time = None
                set_status("Another tree is losing leaves!")
            else:
                falling_chain_active = False
                falling_chain_last_tree = None
                falling_chain_next_time = None
                set_status("All trees have been affected!")


def display():
    gl.glClear(gl.GL_COLOR_BUFFER_BIT | gl.GL_DEPTH_BUFFER_BIT)
    gl.glLoadIdentity()


    cx, cy, cz = get_camera_pos()
    if is_first_person:
        look_dist = 100.0
        yaw_rad = math.radians(cam_yaw)
        pitch_rad = math.radians(cam_pitch)
        lx = cx + look_dist * math.sin(yaw_rad) * math.cos(pitch_rad)
        ly = cy + look_dist * math.sin(pitch_rad)
        lz = cz - look_dist * math.cos(yaw_rad) * math.cos(pitch_rad)
        glu.gluLookAt(cx, cy, cz, lx, ly, lz, 0, 1, 0)
    else:
        glu.gluLookAt(cx, cy, cz, player_pos[0], player_pos[1] + 12, player_pos[2], 0, 1, 0)


    #rraw sky + sun/moon + stars
    celestial_manager.update_and_draw()


    #World
    draw_ground()
    grass_field.update_and_draw()
    draw_pond()


    #trees
    main_tree.draw()
    for t in other_trees:
        t.draw()


    #player (hidden in first-person)
    if not is_first_person:
        draw_minecraft_player(player_pos[0], player_pos[1], player_pos[2], player_facing)


    #Water pouring stream
    draw_water_pour()


    #Weather
    if current_season == 2:
        draw_rain(raindrops)
    elif current_season == 3:
        draw_snow(snowflakes)


    #draw butterflies and birds (AFTER weather but BEFORE UI)
    draw_butterflies_and_birds()


    #first-person hand pot model
    draw_player_hand()


    #HUD / UI (2D on top)
    draw_water_pot_ui()
    draw_score_status()


    #End screens
    if victory:
        draw_victory()
    elif game_over:
        draw_game_over()


    glut.glutSwapBuffers()


def idle():
    global player_speed, player_speed_boosted
    global player_pos, player_facing, walk_anim_phase, last_time
    global watering_pot_pouring, watering_pot_fullness, pour_start_time, total_pour_time
    global game_over, victory, status_message, status_message_timer, trees_saved, game_state


    #lock if over
    if victory:
        game_state = "Victory"
        glut.glutPostRedisplay()
        return
    if game_over:
        game_state = "Game Over"
        glut.glutPostRedisplay()
        return


    #Calculate delta time ONCE at the beginning
    current_time = time.time()
    delta_time = current_time - last_time
    last_time = current_time


    #speed toggle
    player_speed = player_speed_fast if player_speed_boosted else player_speed_normal

        #apply cheat modes
    if cheat_unlimited_water:
        #always keep pot full
        global watering_pot_fullness, total_pour_time
        watering_pot_fullness = 100
        total_pour_time = 0.0

    if cheat_super_speed:
        #super fast speed (much faster than normal boost)
        player_speed = player_speed_fast * 2.5



    #Day/night drift: slowly rotate sun
    celestial_manager.sun_position = (celestial_manager.sun_position + 0.05) % 360.0


    #Continue falling chain logic
    continue_falling_chain()

    #Time Challenge countdown
    global timer_remaining, timer_running
    if game_state == "Playing" and not game_over and not victory:
        if not timer_running:
            #start timer when game actually begins
            timer_running = True
            timer_remaining = timer_total_seconds
        else:
            #decrease timer using delta_time
            timer_remaining -= delta_time
            if timer_remaining <= 0:
                timer_remaining = 0
                game_over = True
                set_status("Time is up!")

    #movement based on camera yaw
    move_vec = np.array([0.0, 0.0, 0.0], dtype=float)
    yaw_rad = math.radians(cam_yaw)
    if move_player_forward:
        move_vec[0] += math.sin(yaw_rad)
        move_vec[2] -= math.cos(yaw_rad)
    if move_player_backward:
        move_vec[0] -= math.sin(yaw_rad)
        move_vec[2] += math.cos(yaw_rad)
    if move_player_left:
        move_vec[0] -= math.cos(yaw_rad)
        move_vec[2] -= math.sin(yaw_rad)
    if move_player_right:
        move_vec[0] += math.cos(yaw_rad)
        move_vec[2] += math.sin(yaw_rad)


    if np.linalg.norm(move_vec) > 0:
        move_vec /= np.linalg.norm(move_vec)
        new_x = player_pos[0] + move_vec[0] * player_speed * 0.1
        new_z = player_pos[2] + move_vec[2] * player_speed * 0.1
        new_x = clamp(new_x, -GROUND_SIZE + 6, GROUND_SIZE - 6)
        new_z = clamp(new_z, -GROUND_SIZE + 6, GROUND_SIZE - 6)
        if not player_collides_tree(new_x, new_z) and not player_collides_pond(new_x, new_z):
            player_pos[0] = new_x
            player_pos[2] = new_z


        walk_anim_phase += walk_anim_speed * delta_time * 60.0
    else:
        pass


    #update trees and count saved when a dead tree begins regrow or gets leaves back
    for t in [main_tree] + other_trees:
        was_dead = (not t.has_leaves and t.leaves_regrow_progress == 0.0)
        t.update()
        if was_dead and (t.has_leaves or t.leaves_regrow_progress > 0.0):
            trees_saved += 1
            set_status("Tree saved!")


    #handle pouring timer + water drain
    if watering_pot_pouring and watering_pot_fullness > 0:
        nearest = min([main_tree] + other_trees,
                      key=lambda tr: dist2d(player_pos[0], player_pos[2], tr.x, tr.z))
        tree_x, tree_z, tree_r = nearest.x, nearest.z, 32 * nearest.size
        d = dist2d(player_pos[0], player_pos[2], tree_x, tree_z)


        #if walked away, stop pouring
        if d > tree_r + 40:
            watering_pot_pouring = False
            nearest.pouring = False
            set_status("Too far from tree - stopped pouring")
        else:
            #face the tree while pouring
            dx = tree_x - player_pos[0]
            dz = tree_z - player_pos[2]
            player_facing = math.degrees(math.atan2(dx, -dz))


            now = time.time()
            if pour_start_time is None:
                pour_start_time = now
            else:
                elapsed = now - pour_start_time
                total_pour_time += elapsed
                nearest.pour_accumulated += elapsed
                pour_start_time = now


                #Decrease pot fullness with total pour time up to 40s -> 0%
                if total_pour_time >= 40.0:
                    total_pour_time = 40.0
                    watering_pot_fullness = 0
                    watering_pot_pouring = False
                    nearest.pouring = False
                    set_status("Watering pot is empty!")
                else:
                    watering_pot_fullness = int(100 * max(0.0, 1.0 - total_pour_time / 40.0))
    else:
        pour_start_time = None
        #trees stop counting if not actively being poured
        for t in [main_tree] + other_trees:
            if not t.pouring:
                #do not hard reset accumulated here; allow multiple short pours to add up
                pass


    #weather particles update
    if current_season == 2:
        #Rain
        remove = []
        for i, drop in enumerate(raindrops):
            if not drop.update():
                remove.append(i)
        for i in reversed(remove):
            del raindrops[i]
        while len(raindrops) < 100:
            raindrops.append(Raindrop())
    elif current_season == 3:
        #Snow
        for flake in snowflakes:
            flake.update()
        while len(snowflakes) < 100:
            snowflakes.append(Snowflake())
           
    # Update butterflies and birds
    # current_time = time.time()
    # delta_time = current_time - last_time
    update_butterflies_and_birds(delta_time)


    #Check game over
    dead_count = sum(1 for t in [main_tree] + other_trees if (not t.has_leaves and t.leaves_regrow_progress == 0.0))
    if dead_count >= MAX_DEAD_TREES or dead_count == len([main_tree] + other_trees):
        game_over = True
        status_message = ""


    #victory condition (you had: >=5; keep same)
    if trees_saved >= 5:
        victory = True
        game_over = True


    #Status message timer
    if status_message:
        global status_message_timer
        if status_message_timer == 0:
            status_message_timer = time.time()
        elif time.time() - status_message_timer > 2.0:
            status_message = ""
            status_message_timer = 0


    glut.glutPostRedisplay()


def reshape(width, height):
    if height == 0:
        height = 1
    gl.glViewport(0, 0, width, height)
    gl.glMatrixMode(gl.GL_PROJECTION)
    gl.glLoadIdentity()
    glu.gluPerspective(60, width / float(height), 1, 2000)
    gl.glMatrixMode(gl.GL_MODELVIEW)


def keyboard(key, x, y):
    global move_player_forward, move_player_backward, move_player_left, move_player_right
    global current_season, is_first_person
    global watering_pot_visible, watering_pot_fullness, watering_pot_pouring
    global player_speed_boosted
    global falling_chain_active, falling_chain_paused
    global game_state, victory
    global total_pour_time


    #reset (q) always allowed
    if key == b'q':
        reset_game()
        return


    #ESC quit
    if key == b'\x1b':
        if hasattr(glut, 'glutLeaveMainLoop'):
            glut.glutLeaveMainLoop()
        else:
            sys.exit(0)


    if game_over:
        return


    if key == b'w': move_player_forward = True
    elif key == b's': move_player_backward = True
    elif key == b'a': move_player_left = True
    elif key == b'd': move_player_right = True


    elif key == b'1':  #Summer
        set_status("Summer")
        set_season(1)
    elif key == b'2':  #rainy
        set_status("Rainy")
        set_season(2)
    elif key == b'3':  #winter
        set_status("Winter")
        set_season(3)

        #cheat codes
    elif key == b'c':
        global cheat_unlimited_water
        cheat_unlimited_water = not cheat_unlimited_water
        set_status("Unlimited Water ON" if cheat_unlimited_water else "Unlimited Water OFF")

    elif key == b'b':
        global cheat_super_speed
        cheat_super_speed = not cheat_super_speed
        set_status("Super Speed ON" if cheat_super_speed else "Super Speed OFF")

    elif key == b'l':
        global cheat_light_all_trees
        #Instantly regrow all trees
        for t in [main_tree] + other_trees:
            t.has_leaves = True
            t.leaves_regrow_progress = 1.0
            t.regrow_start_time = None
            t.falling_leaves = []
        set_status("All trees regrown (Cheat Mode)")


    elif key == b'f':
        #start or toggle pause of falling chain
        if falling_chain_active:
            falling_chain_paused = not falling_chain_paused
            game_state = "Paused" if falling_chain_paused else "Playing"
            set_status("Tree decay paused" if falling_chain_paused else "Tree decay resumed")
        else:
            start_random_tree_falling()


    elif key == b'g':
        #toggle pot visibility
        watering_pot_visible = not watering_pot_visible
        set_status("Watering pot equipped" if watering_pot_visible else "Watering pot stored")


    elif key == b'h':
        #refill at pond if close enough
        pond_x, pond_z, pond_r = -200, 0, 60
        if watering_pot_visible and dist2d(player_pos[0], player_pos[2], pond_x, pond_z) < (pond_r + 30):
            watering_pot_fullness = 100
            total_pour_time = 0.0
            set_status("Pot refilled")
        else:
            set_status("Move closer to pond to refill")


    elif key == b'j':
        #Toggle pouring at nearest tree if close enough and have water
        if watering_pot_visible and watering_pot_fullness > 0 and total_pour_time < 40.0:
            nearest = min([main_tree] + other_trees,
                          key=lambda t: dist2d(player_pos[0], player_pos[2], t.x, t.z))
            tree_r = 32 * nearest.size
            if dist2d(player_pos[0], player_pos[2], nearest.x, nearest.z) < (tree_r + 40):
                nearest.pouring = not nearest.pouring
                #start pouring only if turning on
                global watering_pot_pouring
                watering_pot_pouring = nearest.pouring
                if watering_pot_pouring:
                    set_status("Pouring...")
                else:
                    set_status("Stopped pouring")
            else:
                set_status("Move closer to tree")
        elif not watering_pot_visible:
            set_status("Equip watering pot first (G)")
        elif watering_pot_fullness <= 0:
            set_status("Watering pot is empty - refill at pond (H)")


    elif key == b'k':
        #stop pouring
        watering_pot_pouring = False
        for t in [main_tree] + other_trees:
            t.pouring = False
        set_status("Stopped pouring")


    elif key == b'v':
        #switch camera mode
        is_first_person = not is_first_person
        set_status("First Person" if is_first_person else "Third Person")

    elif key == b'i':
        #speed boost toggle
        player_speed_boosted = not player_speed_boosted
        set_status("Speed Boost ON" if player_speed_boosted else "Speed Boost OFF")


def keyboard_up(key, x, y):
    global move_player_forward, move_player_backward, move_player_left, move_player_right
    if game_over:
        return
    if key == b'w': move_player_forward = False
    elif key == b's': move_player_backward = False
    elif key == b'a': move_player_left = False
    elif key == b'd': move_player_right = False


def special_keys(key, x, y):
    #Arrow keys: adjust sun position manually.
    if game_over:
        return
    if key == glut.GLUT_KEY_LEFT:
        celestial_manager.sun_position = (celestial_manager.sun_position - 2) % 360
    elif key == glut.GLUT_KEY_RIGHT:
        celestial_manager.sun_position = (celestial_manager.sun_position + 2) % 360


def mouse_motion(x, y):
    #Mouse look: yaw/pitch, keep cursor centered (requires FreeGLUT).
    global mouse_last_x, mouse_last_y, cam_yaw, cam_pitch
    if game_over:
        return
    dx = x - mouse_last_x
    dy = y - mouse_last_y
    cam_yaw += dx * mouse_sensitivity
    cam_pitch -= dy * mouse_sensitivity
    cam_pitch = clamp(cam_pitch, -10.0, 80.0)  #do not look below horizon
    mouse_last_x = x
    mouse_last_y = y


    #keep cursor centered to allow infinite look 
    try:
        glut.glutWarpPointer(WINDOW_WIDTH // 2, WINDOW_HEIGHT // 2)
        mouse_last_x = WINDOW_WIDTH // 2
        mouse_last_y = WINDOW_HEIGHT // 2
    except Exception:
        #If warp not supported, ignore
        pass


def reset_player():
    global player_pos, player_facing, walk_anim_phase
    player_pos = [0.0, player_height / 2, 200.0]
    player_facing = 0.0
    walk_anim_phase = 0.0


def reset_game():
    global game_over, victory, status_message, status_message_timer
    global trees_saved, total_pour_time, watering_pot_fullness, watering_pot_visible, watering_pot_pouring
    global falling_chain_active, falling_chain_paused, falling_chain_last_tree, falling_chain_next_time
    global cam_yaw, cam_pitch
   
    #reset trees
    main_tree.reset()
    for t in other_trees:
        t.reset()
   
    #reset player
    reset_player()
   
    #eset watering pot
    watering_pot_fullness = 0
    total_pour_time = 0.0
    watering_pot_visible = False
    watering_pot_pouring = False
   
    #reset game state
    game_over = False
    victory = False

        #reset cheat modes
    global cheat_unlimited_water, cheat_super_speed, cheat_light_all_trees
    cheat_unlimited_water = False
    cheat_super_speed = False
    cheat_light_all_trees = False
        #Reset timer
    global timer_remaining, timer_running
    timer_remaining = timer_total_seconds
    timer_running = False

    status_message = ""
    status_message_timer = 0
    trees_saved = 0
    game_state = "Paused"
    falling_chain_active = False
    falling_chain_paused = True
    falling_chain_last_tree = None
    falling_chain_next_time = None
   
    #reset camera
    cam_yaw = 0.0
    cam_pitch = 20.0


    #reset butterflies and birds
    global butterflies, birds
    butterflies = [Butterfly() for _ in range(10)]
    birds = [Bird() for _ in range(5)]
   
    set_status("Game reset! Press F to start tree decay.")

#main functions
def main():
    glut.glutInit(sys.argv)
    glut.glutInitDisplayMode(glut.GLUT_DOUBLE | glut.GLUT_RGB | glut.GLUT_DEPTH)
    glut.glutInitWindowSize(WINDOW_WIDTH, WINDOW_HEIGHT)
    glut.glutCreateWindow(b"Tree Saver Game - Water the Trees to Save Them!")
   
    gl.glEnable(gl.GL_DEPTH_TEST)
    glut.glutDisplayFunc(display)
    glut.glutReshapeFunc(reshape)
    glut.glutKeyboardFunc(keyboard)
    glut.glutKeyboardUpFunc(keyboard_up)
    glut.glutSpecialFunc(special_keys)
    glut.glutPassiveMotionFunc(mouse_motion)
    glut.glutIdleFunc(idle)
   
    #hide cursor and center it (for mouse look)
    try:
        glut.glutSetCursor(glut.GLUT_CURSOR_NONE)
        glut.glutWarpPointer(WINDOW_WIDTH // 2, WINDOW_HEIGHT // 2)
    except:
        pass
   
    print("Tree Saver Game Controls:")
    print("WASD - Move")
    print("Mouse - Look around")
    print("1/2/3 - Change seasons")
    print("F - Start/pause tree decay")
    print("G - Toggle watering pot")
    print("H - Refill at pond (when close)")
    print("J - Pour water on nearest tree")
    print("K - Stop pouring")
    print("V - Toggle camera view")
    print("L - Toggle speed boost")
    print("Q - Reset game")
    print("ESC - Quit")
   
    #start the main loop
    glut.glutMainLoop()
if __name__ == "__main__":
    main()
