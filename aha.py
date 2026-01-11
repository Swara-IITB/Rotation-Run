import pygame
import sys
import random
import math
import os

###################################################################
pygame.init()
window_SIZE = 600
screen = pygame.display.set_mode((window_SIZE, window_SIZE))
clock = pygame.time.Clock()

#font inititalization
font = pygame.font.SysFont(None, 36)
big_font = pygame.font.SysFont(None, 72)
#################### Game states ##################################
STATE_MENU = 0
STATE_GAME = 1
STATE_GAME_OVER = 2
state = STATE_MENU
##################### Functions ###########################
def too_close_to_player(px, py, sx, sy, min_dist=140):
    dx = (px + player_SIZE/2) - sx
    dy = (py + player_SIZE/2) - sy
    return dx*dx + dy*dy < min_dist*min_dist

def rotate_vector(vx, vy, angle_deg):
    ang = math.radians(angle_deg)
    s, c = math.sin(ang), math.cos(ang)
    return (vx*c - vy*s, vx*s + vy*c)

def draw_button(screen, text, x, y, w, h, mouse, click):
    rect = pygame.Rect(x, y, w, h)
    hovered = rect.collidepoint(mouse)

    color = (80,80,120) if hovered else (50,50,80)
    pygame.draw.rect(screen, color, rect, border_radius=12)

    label = font.render(text, True, (255,255,255))
    screen.blit(label, (x + w//2 - label.get_width()//2,
                        y + h//2 - label.get_height()//2))

    return hovered and click

def menu_screen():
    global state

    while state == STATE_MENU:
        mouse = pygame.mouse.get_pos()
        click = False

        for event in pygame.event.get():
            if event.type == pygame.QUIT:
                pygame.quit()
                sys.exit()
            if event.type == pygame.MOUSEBUTTONDOWN and event.button == 1:
                click = True

        screen.fill((20,20,30))

        title = big_font.render("ROTATION RUN", True, (200,200,255))
        screen.blit(title, (window_SIZE//2 - title.get_width()//2, 150))

        # Buttons
        if draw_button(screen,"Start Game", 200, 300, 200, 50, mouse, click):
            state = STATE_GAME
            return

        if draw_button(screen,"Quit", 200, 370, 200, 50, mouse, click):
            pygame.quit()
            sys.exit()

        pygame.display.flip()
        clock.tick(60)

def game_over_screen(score, high_score):
    global state

    while state == STATE_GAME_OVER:
        mouse = pygame.mouse.get_pos()
        click = False

        for event in pygame.event.get():
            if event.type == pygame.QUIT:
                pygame.quit()
                sys.exit()
            if event.type == pygame.MOUSEBUTTONDOWN and event.button == 1:
                click = True

        screen.fill((10,10,20))

        game_over_text = big_font.render("GAME OVER", True, (255, 80, 80))
        screen.blit(game_over_text, (window_SIZE//2 - game_over_text.get_width()//2, 150))

        score_text = font.render(f"Score: {score}", True, (255,255,255))
        screen.blit(score_text, (window_SIZE//2 - score_text.get_width()//2, 260))

        high_text = font.render(f"High Score: {high_score}", True, (255,255,0))
        screen.blit(high_text, (window_SIZE//2 - high_text.get_width()//2, 300))

        # Buttons
        if draw_button(screen,"Restart", 200, 360, 200, 50, mouse, click):
            state = STATE_GAME
            reset_game()
            return

        if draw_button(screen,"Quit", 200, 430, 200, 50, mouse, click):
            pygame.quit()
            sys.exit()

        pygame.display.flip()
        clock.tick(60)

def reset_game():
    global player_x, player_y, player_velx, player_vely
    global world_angle, rotation_vel, on_ground
    global spikes, score, shields, coin_list
    global spawn_cd, game_over, initial_spawn_delay, player_shield 
    global difficulty, jumps_since_last_increase, difficulty_jump_interval
    global collected_coins, kill_mode, selected_spike_index

    collected_coins = 0
    kill_mode = False
    selected_spike_index = 0

    player_shield = 0
    game_over = False
    initial_spawn_delay = 60

    player_x = window_SIZE//2 - player_SIZE//2
    player_y = window_SIZE - player_SIZE - gr_width
    player_velx = 0
    player_vely = 0

    world_angle = 0
    rotation_vel = 0
    on_ground = True

    spikes = []
    shields = []
    coin_list = []

    score = 0
    difficulty = 1.0
    jumps_since_last_increase = 0
    difficulty_jump_interval = 30
    spawn_cd = {"top":0, "bottom":0, "left":0, "right":0}

def get_background_color(difficulty):
    base_colors = [
        (40, 20, 110),    
        (30, 20, 90),    
        (20, 20, 50),    
        (20, 20, 30),
        (10,10,10)      
    ]

    # Clamp difficulty to existing color range
    d = int(min(difficulty-1, len(base_colors) - 1))
    return base_colors[d]

##################### Classes ##############################
class Spikes:
    def __init__(self,x,y,w,h,vx,vy,lifetime,wall):
        self.rect = pygame.Rect(x,y,w,h)
        self.vx = vx
        self.vy = vy
        self.lifetime = lifetime
        self.wall = wall
    
    def update(self, world_angle):
        rvx, rvy = rotate_vector(self.vx, self.vy, world_angle)
        self.rect.x += rvx
        self.rect.y += rvy
        self.lifetime -= 1

    def draw(self,screen, c = (255,80,80)):
        pygame.draw.rect(screen, c, self.rect)

    
    def is_dead(self):
        return self.lifetime <= 0

class Shield:
    def __init__(self, x, y, w, h, vx, vy, lifetime, wall):
        self.rect = pygame.Rect(x, y, w, h)
        self.vx = vx
        self.vy = vy
        self.lifetime = lifetime
        self.wall = wall

    def update(self, angle):
        rvx, rvy = rotate_vector(self.vx, self.vy, angle)
        self.rect.x += rvx
        self.rect.y += rvy
        self.lifetime -= 1

    def draw(self, screen):
        pygame.draw.rect(screen, (80, 200, 255), self.rect)  # light blue

    def is_dead(self):
        return self.lifetime <= 0

class Coin:
    def __init__(self,x,y,radius,vx,vy,wall):
        self.x = x
        self.y = y
        self.radius = radius
        self.vx = vx
        self.vy = vy
        self.wall = wall
        self.collected = False
        
    def update(self, angle):
        rvx, rvy = rotate_vector(self.vx, self.vy, angle)
        self.x += rvx
        self.y += rvy

    def draw(self, screen):
        pygame.draw.circle(screen, (255, 215, 0), (int(self.x), int(self.y)), self.radius)
####################################################################

menu_screen()

####################################################################

initial_spawn_delay = 60
player_shield = 0

# coins related stuff
collected_coins = 0
kill_mode = False
kill_cost = 5
coin_radius = 10
coin_list = []
selected_spike_index = 0

# difficulty related stuff
difficulty = 1.0
jumps_since_last_increase = 0
difficulty_jump_interval = 30

# High Score Loading
high_score = 0
if os.path.exists("highscore.txt"):
    with open("highscore.txt", "r") as f:
        try:
            high_score = int(f.read().strip())
        except:
            high_score = 0

# player properties
player_SIZE = 30
gr_width = 2
player_x = window_SIZE//2 - player_SIZE//2
player_y = window_SIZE - player_SIZE - gr_width

player_velx = 0
player_vely = 0

# gravity direction (0° = downward)
world_angle = 0
g_strength = 0.8
jump_strength = 20
on_ground = True

# world rotation
rotation_vel = 0
rotation_speed = 90 / 38 # measured time T_T

# wall properties
wall_thickness = gr_width
top_wall_y = 0
bottom_wall_y = window_SIZE - gr_width
left_wall_x = 0
right_wall_x = window_SIZE - wall_thickness

# Spikes
spikes = []
spawn_cd = {"top":0, "bottom":0, "left":0, "right":0}
shields = []

score = 0
running = True
game_over = False

####################################################################

while running:
    for event in pygame.event.get():
        if event.type == pygame.QUIT:
            running = False
    
        if event.type == pygame.KEYDOWN:
            if (event.key == pygame.K_RIGHT or event.key == pygame.K_LEFT) and on_ground and not kill_mode:

                # Rotate world logically
                rotation_dir = 1 if event.key == pygame.K_LEFT else -1
                rotation_vel = rotation_dir * rotation_speed

                # Jump in opposite direction of gravity
                jx, jy = rotate_vector(0, -jump_strength, world_angle)
                player_velx += jx
                player_vely += jy

                on_ground = False
                score += 1
                jumps_since_last_increase += 1
                if jumps_since_last_increase >= difficulty_jump_interval:
                    jumps_since_last_increase = 0
                    difficulty += 1
                    difficulty_jump_interval+=10

            # spike kill mode
            if event.key == pygame.K_k:
                if collected_coins >= kill_cost and len(spikes) > 0:
                    kill_mode = True
                    selected_spike_index = 0

            if event.key == pygame.K_TAB and kill_mode:
                if len(spikes) > 0:
                    selected_spike_index = (selected_spike_index+1) % len(spikes)
            
            if kill_mode and event.key == pygame.K_RETURN:
                if len(spikes) > 0:
                    sp = spikes[selected_spike_index]
                    spikes.remove(sp)
                    collected_coins -= kill_cost
                kill_mode = False
            
            if kill_mode and event.key == pygame.K_ESCAPE:
                kill_mode = False

    if not kill_mode:
        # Update world rotation
        world_angle += rotation_vel
        world_angle %= 360

        if on_ground:
            rotation_vel = 0
            world_angle = round(world_angle / 90) * 90

        # Gravity direction
        gx, gy = rotate_vector(0, g_strength, world_angle)

        player_velx += gx
        player_vely += gy
        player_x += player_velx
        player_y += player_vely

        # Gravity direction for ground detection
        downx, downy = rotate_vector(0, 1, world_angle)

    landed = False

    player_rect = pygame.Rect(player_x, player_y, player_SIZE, player_SIZE)

    # Horizontal gravity
    if abs(downx) > abs(downy):
        if downx > 0:
            if player_rect.right >= right_wall_x:
                player_rect.right = right_wall_x
                player_x = player_rect.x
                player_velx = player_vely = 0
                landed = True
        else:
            if player_rect.left <= left_wall_x + wall_thickness:
                player_rect.left = left_wall_x + wall_thickness
                player_x = player_rect.x
                player_velx = player_vely = 0
                landed = True

    # Vertical gravity
    else:
        if downy > 0:
            if player_rect.bottom >= bottom_wall_y:
                player_rect.bottom = bottom_wall_y
                player_y = player_rect.y
                player_velx = player_vely = 0
                landed = True
        else:
            if player_rect.top <= top_wall_y + wall_thickness:
                player_rect.top = top_wall_y + wall_thickness
                player_y = player_rect.y
                player_velx = player_vely = 0
                landed = True

    # --- Handle Landing Event ---
    if landed and not on_ground:
        on_ground = True
    
    if not kill_mode:
        # Spike spawning
        if initial_spawn_delay >0 :
            initial_spawn_delay-=1
        else:
            walls = ["top", "bottom", "left", "right"]
            counts = {"top":0,"bottom":0,"left":0,"right":0}
            for s in spikes:
                counts[s.wall] += 1

            for wall in walls:
                if spawn_cd[wall] > 0:
                    spawn_cd[wall] -= 1
                    continue

                if counts[wall] < min(6, 2 + difficulty) and random.random() < 0.1:

                    if wall == "bottom":
                        x = random.randint(wall_thickness, window_SIZE - wall_thickness - 20)
                        y = bottom_wall_y - 20
                        while too_close_to_player(player_x, player_y, x, y):
                            x = random.randint(wall_thickness, window_SIZE - wall_thickness - 20)
                            y = bottom_wall_y - 20
                        spikes.append(Spikes(x,y,20,20,difficulty,0,400,wall))

                    elif wall == "top":
                        x = random.randint(wall_thickness, window_SIZE - wall_thickness - 20)
                        y = top_wall_y + wall_thickness
                        while too_close_to_player(player_x, player_y, x, y):
                            x = random.randint(wall_thickness, window_SIZE - wall_thickness - 20)
                            y = top_wall_y + wall_thickness
                        spikes.append(Spikes(x,y,20,20,difficulty,0,400,wall))

                    elif wall == "left":
                        x = left_wall_x + wall_thickness
                        y = random.randint(wall_thickness, window_SIZE - wall_thickness - 20)
                        while too_close_to_player(player_x, player_y, x, y):
                            x = left_wall_x + wall_thickness
                            y = random.randint(wall_thickness, window_SIZE - wall_thickness - 20)
                        spikes.append(Spikes(x,y,20,20,0,difficulty,400,wall))

                    elif wall == "right":
                        x = right_wall_x - 20
                        y = random.randint(wall_thickness, window_SIZE - wall_thickness - 20)
                        while too_close_to_player(player_x, player_y, x, y):
                            x = right_wall_x - 20
                            y = random.randint(wall_thickness, window_SIZE - wall_thickness - 20)
                        spikes.append(Spikes(x,y,20,20,0,difficulty,400,wall))

                    base_cd = random.randint(60, 180)
                    spawn_cd[wall] = max(int(base_cd / (1 + difficulty * 0.25)), 20)

        # ---------------- SHIELD SPAWNING ----------------
        # Rare spawn chance: 1% per frame
        if random.random() < min(0.001*difficulty,0.8):

            wall = random.choice(["top", "bottom", "left", "right"])

            if wall == "bottom":
                x = random.randint(wall_thickness, window_SIZE - wall_thickness - 20)
                y = bottom_wall_y - 20
                while too_close_to_player(player_x, player_y, x, y):
                    x = random.randint(wall_thickness, window_SIZE - wall_thickness - 20)
                    y = bottom_wall_y - 20
                shields.append(Shield(x, y, 20, 20, 2, 0, 500, wall))

            elif wall == "top":
                x = random.randint(wall_thickness, window_SIZE - wall_thickness - 20)
                y = top_wall_y + wall_thickness
                while too_close_to_player(player_x, player_y, x, y):
                    x = random.randint(wall_thickness, window_SIZE - wall_thickness - 20)
                    y = top_wall_y + wall_thickness
                shields.append(Shield(x, y, 20, 20, 2, 0, 500, wall))

            elif wall == "left":
                x = left_wall_x + wall_thickness
                y = random.randint(wall_thickness, window_SIZE - wall_thickness - 20)
                while too_close_to_player(player_x, player_y, x, y):
                    x = left_wall_x + wall_thickness
                    y = random.randint(wall_thickness, window_SIZE - wall_thickness - 20)
                shields.append(Shield(x, y, 20, 20, 0, 2, 500, wall))

            elif wall == "right":
                x = right_wall_x - 20
                y = random.randint(wall_thickness, window_SIZE - wall_thickness - 20)
                while too_close_to_player(player_x, player_y, x, y):
                    x = right_wall_x - 20
                    y = random.randint(wall_thickness, window_SIZE - wall_thickness - 20)
                shields.append(Shield(x, y, 20, 20, 0, 2, 500, wall))

        # ---------------- COIN SPAWNING ----------------
        # 1% chance of spawning
        if random.random() < 0.01:

            wall = random.choice(["top", "bottom", "left", "right"])

            if wall == "bottom":
                x = random.randint(wall_thickness, window_SIZE - wall_thickness - 20)
                y = bottom_wall_y - 20
                while too_close_to_player(player_x, player_y, x, y):
                    x = random.randint(wall_thickness, window_SIZE - wall_thickness - 20)
                    y = bottom_wall_y - 20
                coin_list.append(Coin(x, y, coin_radius, 2, 0, wall))

            elif wall == "top":
                x = random.randint(wall_thickness, window_SIZE - wall_thickness - 20)
                y = top_wall_y + wall_thickness
                while too_close_to_player(player_x, player_y, x, y):
                    x = random.randint(wall_thickness, window_SIZE - wall_thickness - 20)
                    y = top_wall_y + wall_thickness
                coin_list.append(Coin(x, y, coin_radius, 2, 0, wall))

            elif wall == "left":
                x = left_wall_x + wall_thickness
                y = random.randint(wall_thickness, window_SIZE - wall_thickness - 20)
                while too_close_to_player(player_x, player_y, x, y):
                    x = left_wall_x + wall_thickness
                    y = random.randint(wall_thickness, window_SIZE - wall_thickness - 20)
                coin_list.append(Coin(x, y, coin_radius, 0, 2, wall))

            elif wall == "right":
                x = right_wall_x - 20
                y = random.randint(wall_thickness, window_SIZE - wall_thickness - 20)
                while too_close_to_player(player_x, player_y, x, y):
                    x = right_wall_x - 20
                    y = random.randint(wall_thickness, window_SIZE - wall_thickness - 20)
                coin_list.append(Coin(x, y, coin_radius, 0, 2, wall))
        # Update spikes
        alive = []
        for sp in spikes:
            sp.update(world_angle)

            # --- Horizontal wall collision ---
            if sp.rect.left < wall_thickness:
                sp.rect.left = wall_thickness
                sp.vx = abs(sp.vx) + abs(sp.vy)
                sp.vy = 0

            elif sp.rect.right > right_wall_x:
                sp.rect.right = right_wall_x
                sp.vx = -abs(sp.vx) - abs(sp.vy)
                sp.vy = 0
            # --- Vertical wall collision ---
            if sp.rect.top < wall_thickness:
                sp.rect.top = wall_thickness
                sp.vy = abs(sp.vy) + abs(sp.vx)
                sp.vx = 0

            elif sp.rect.bottom > bottom_wall_y:
                sp.rect.bottom = bottom_wall_y
                sp.vy = -abs(sp.vy) - abs(sp.vx)
                sp.vx = 0

            if not sp.is_dead():
                alive.append(sp)
        spikes = alive

        # Update shields
        new_shields = []
        for sh in shields:
            sh.update(world_angle)

            # --- Horizontal wall collision ---
            if sh.rect.left < wall_thickness:
                sh.rect.left = wall_thickness
                sh.vx = abs(sh.vx) + abs(sh.vy)
                sh.vy = 0

            elif sh.rect.right > right_wall_x:
                sh.rect.right = right_wall_x
                sh.vx = -abs(sh.vx) - abs(sh.vy)
                sh.vy = 0
            # --- Vertical wall collision ---
            if sh.rect.top < wall_thickness:
                sh.rect.top = wall_thickness
                sh.vy = abs(sh.vy) + abs(sh.vx)
                sh.vx = 0

            elif sh.rect.bottom > bottom_wall_y:
                sh.rect.bottom = bottom_wall_y
                sh.vy = -abs(sh.vy) - abs(sh.vx)
                sh.vx = 0

            if not sh.is_dead():
                new_shields.append(sh)

        shields = new_shields
        

    ####################################################################
    # DRAWING
    ####################################################################
    score_text = font.render(f"Score: {score}", True, (255,255,255))
    shield_text = font.render(f"Shields: {player_shield}", True, (80,200,255))
    coin_text = font.render(f"Coins: {collected_coins}", True, (255, 215, 0))

    world_surface = pygame.Surface((window_SIZE,window_SIZE),pygame.SRCALPHA)
    world_surface.fill((0,0,0,0)) # transparent

    pygame.draw.rect(world_surface,(125,100,125),(0,top_wall_y, window_SIZE,wall_thickness))
    pygame.draw.rect(world_surface,(125,100,125),(0,bottom_wall_y, window_SIZE,wall_thickness))
    pygame.draw.rect(world_surface,(125,100,125),(right_wall_x,0, wall_thickness,window_SIZE))
    pygame.draw.rect(world_surface,(125,100,125),(left_wall_x,0, wall_thickness,window_SIZE))

    for spike in spikes:
        spike.draw(world_surface)
    if kill_mode and len(spikes) > 0:
        sp = spikes[selected_spike_index]
        pygame.draw.rect(world_surface, (255,255,0), sp.rect, 3)  # gold outline

    for sh in shields:
        sh.draw(world_surface)

    for cn in coin_list:
        if not kill_mode:
            cn.update(world_angle)

            # --- Horizontal wall collision ---
            if cn.x - cn.radius < wall_thickness:
                cn.x = wall_thickness + cn.radius
                cn.vx = abs(cn.vx) + abs(cn.vy)
                cn.vy = 0

            elif cn.x + cn.radius > right_wall_x:
                cn.x = right_wall_x  - cn.radius
                cn.vx = -abs(cn.vx) - abs(cn.vy)
                cn.vy = 0
            # --- Vertical wall collision ---
            if cn.y - cn.radius < wall_thickness:
                cn.y = wall_thickness + cn.radius
                cn.vy = abs(cn.vy) + abs(cn.vx)
                cn.vx = 0

            elif cn.y + cn.radius > bottom_wall_y:
                cn.y  = bottom_wall_y  - cn.radius
                cn.vy = -abs(cn.vy) - abs(cn.vx)
                cn.vx = 0

        cn.draw(world_surface)

        # collision check to collect coin
        if not cn.collected and player_rect.colliderect(pygame.Rect(cn.x-cn.radius, cn.y - cn.radius,cn.radius*2,cn.radius*2)):
            cn.collected = True
            collected_coins += 1
            coin_list.remove(cn)


    pygame.draw.rect(world_surface,(200,200,255),player_rect)
    rotated_world = pygame.transform.rotate(world_surface, world_angle)
    rot_rect = rotated_world.get_rect(center = (window_SIZE//2, window_SIZE//2))

    screen.fill(get_background_color(difficulty))

    screen.blit(rotated_world, rot_rect)
    if not kill_mode:
        screen.blit(score_text, (10, 10))
        screen.blit(shield_text, (window_SIZE-wall_thickness-150, 10))
        screen.blit(coin_text, (10, 50))
    # kill mode msg
    if kill_mode:
        msg = font.render("TAB = Next Spike | ENTER = Kill | ESC = Cancel", True, (255, 240, 120))
        screen.blit(msg, (window_SIZE//2 - msg.get_width()//2, 40))


    pygame.display.flip()

    # ---------------- COLLISIONS WITH SHIELDS ----------------
    for sh in shields:
        if player_rect.colliderect(sh.rect):
            player_shield += 1
            shields.remove(sh)

    # ---------------- COLLISIONS WITH SPIKES ----------------
    for sp in spikes:
        if player_rect.colliderect(sp.rect):
            if player_shield > 0:
                player_shield -= 1
                spikes.remove(sp)
            else:
                game_over = True
                break

    
    if game_over:
        # Save high score
        if score > high_score:
            high_score = score
            with open("highscore.txt", "w") as f:
                f.write(str(high_score))

        # ------------------------- GAME OVER SCREEN -------------------------
        state = STATE_GAME_OVER
        game_over_screen(score, high_score)

    clock.tick(60)

pygame.quit()
sys.exit()
