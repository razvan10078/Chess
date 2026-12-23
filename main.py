import pygame

pygame.init()
pygame.mixer.init()
PYGAME_DETECT_AVX2 = 1

width = 1536
height = 1536
dim = height / 12
offset_x = (width - dim * 8) / 2
offset_y = (height - dim * 8) / 2

screen = pygame.display.set_mode((width, height), pygame.RESIZABLE)
pygame.display.set_caption("Sah")

move_sound = pygame.mixer.Sound("Asset/Move.mp3")
check_sound = pygame.mixer.Sound("Asset/GenericNotify.mp3")

smallFont = pygame.font.Font('freesansbold.ttf', 36)
hugeFont = pygame.font.Font('freesansbold.ttf', 72)
font = pygame.font.Font('freesansbold.ttf', 48)
medFont = pygame.font.Font('freesansbold.ttf', 42)
boardFont = pygame.font.SysFont('Arial', 32, bold=True)

whiteTurn = font.render("White's Turn", True, (252, 246, 227))
blackTurn = font.render("Black's Turn", True, (0, 0, 0))
ch = medFont.render("Check!", True, (247, 35, 35))
whiteWon = hugeFont.render("Checkmate White won!", True, (0, 0, 0))
blackWon = hugeFont.render("Checkmate Black won!", True, (0, 0, 0))
stalemateMsg = hugeFont.render("Stalemate! Draw.", True, (0, 0, 0))
rst = font.render("Press R to restart", True, (0, 0, 0))
promo_label = font.render("Promote to:", True, (0, 0, 0))

box = whiteTurn.get_rect()
box.center = (width / 2, offset_y / 2)
chBox = ch.get_rect()
chBox.center = (width / 2, offset_y / 2 * 1.5)
endBox = whiteWon.get_rect()
endBox.center = (width / 2, height / 2)
rstBox = rst.get_rect()
rstBox.center = (width / 2, offset_y)

columns = ['A', 'B', 'C', 'D', 'E', 'F', 'G', 'H']
rows = ['8', '7', '6', '5', '4', '3', '2', '1']

col_labels = [boardFont.render(c, True, (0, 0, 0)) for c in columns]
row_labels = [boardFont.render(r, True, (0, 0, 0)) for r in rows]
col_label_rects = []
row_label_rects = []


def build_label_rects():
    global col_label_rects, row_label_rects
    col_label_rects = [
        col_labels[i].get_rect(center=(offset_x + i * dim + dim / 2, offset_y + dim * 8 + dim * 0.5))
        for i in range(8)
    ]
    row_label_rects = [
        row_labels[i].get_rect(center=(offset_x - dim * 0.5, offset_y + i * dim + dim / 2))
        for i in range(8)
    ]


build_label_rects()

menu_title = hugeFont.render("Chess", True, (230, 210, 140))
menu_subtitle = smallFont.render("Select Time Control", True, (200, 200, 200))
menu_hint = smallFont.render("Click a mode to start", True, (120, 120, 140))
menu_btn_surfs = [
    {
        "lbl_norm": font.render(name, True, (230, 220, 180)),
        "lbl_hov": font.render(name, True, (20, 20, 20)),
        "sub_norm": smallFont.render(sub_text, True, (160, 160, 160)),
        "sub_hov": smallFont.render(sub_text, True, (40, 40, 40)),
    }
    for name, sub_text in [("Bullet", "1 minute"), ("Rapid", "5 minutes"), ("Standard", "10 minutes")]
]

RAW_IMAGES = {}


def load_image(path):
    if path not in RAW_IMAGES:
        RAW_IMAGES[path] = pygame.image.load(path).convert_alpha()
    return RAW_IMAGES[path]


PROMO_OPTIONS = ["regina", "tura", "nebun", "cal"]
PROMO_PATHS = {
    "white": ["Asset/white-queen.png", "Asset/white-rook.png", "Asset/white-bishop.png", "Asset/white-knight.png"],
    "black": ["Asset/black-queen.png", "Asset/black-rook.png", "Asset/black-bishop.png", "Asset/black-knight.png"],
}
PROMO_IMAGES = {
    color: [pygame.transform.scale(load_image(path), (80, 80)) for path in paths]
    for color, paths in PROMO_PATHS.items()
}

try:
    menu_wk_raw = load_image("Asset/white-king.png")
    menu_bk_raw = load_image("Asset/black-king.png")
except Exception:
    menu_wk_raw = None
    menu_bk_raw = None

menu_wk = None
menu_bk = None


def build_menu_assets():
    global menu_wk, menu_bk
    if menu_wk_raw is not None and menu_bk_raw is not None:
        icon_size = max(1, int(min(width, height) * 0.07))
        menu_wk = pygame.transform.scale(menu_wk_raw, (icon_size, icon_size))
        menu_bk = pygame.transform.scale(menu_bk_raw, (icon_size, icon_size))


build_menu_assets()


def build_glow_surface(size, color=(255, 0, 0), glow_thickness=75):
    surf = pygame.Surface(size, pygame.SRCALPHA)
    screen_w, screen_h = size
    r, g, b = color
    for i in range(glow_thickness):
        inset_rect = pygame.Rect(i, i, screen_w - (i * 2), screen_h - (i * 2))
        if inset_rect.width <= 0 or inset_rect.height <= 0:
            break
        alpha = int(255 - (255 * (i / glow_thickness)))
        pygame.draw.rect(surf, (r, g, b, alpha), inset_rect, width=1)
    return surf


def build_promo_overlay(size):
    overlay = pygame.Surface(size, pygame.SRCALPHA)
    overlay.fill((0, 0, 0, 140))
    return overlay


glow_surface = build_glow_surface((width, height), (255, 0, 0), glow_thickness=75)
promo_overlay = build_promo_overlay((width, height))

TIME_OPTIONS = [
    ("Bullet", "1 min", 60),
    ("Rapid", "5 min", 300),
    ("Standard", "10 min", 600),
]
CLOCK_TIME = 600
white_time = CLOCK_TIME
black_time = CLOCK_TIME
last_tick = pygame.time.get_ticks()
time_out = None

last_white_sec = None
last_black_sec = None
wt_surf = None
bt_surf = None
wt_rect = None
wt_bg_rect = None
bt_rect = None
bt_bg_rect = None


class square(pygame.sprite.Sprite):
    def __init__(self, color, x, y):
        super().__init__()
        self.color = color
        self.surf = pygame.Surface((dim, dim))
        if self.color == "black":
            self.surf.fill((94, 94, 112))
        else:
            self.surf.fill((255, 255, 255))
        self.rect = self.surf.get_rect()
        self.rect.topleft = (x, y)

    def updateColor(self):
        self.surf.fill((245, 88, 99))

    def resetColor(self):
        if self.color == "black":
            self.surf.fill((94, 94, 112))
        else:
            self.surf.fill((255, 255, 255))


class Piece(pygame.sprite.Sprite):
    def __init__(self, color, piece_type, image_path, col, row, offset_x=None, offset_y=None):
        super().__init__()
        self.color = color
        self.piece_type = piece_type
        self.moved = False
        self.col = col
        self.row = row
        self.dim = dim
        self.offset_x = (width - dim * 8) / 2 if offset_x is None else offset_x
        self.offset_y = (height - dim * 8) / 2 if offset_y is None else offset_y
        self.image_path = image_path
        self.image = pygame.transform.scale(load_image(image_path), (int(dim), int(dim)))
        self.rect = self.image.get_rect()
        self.updatePosition()

    def updatePosition(self):
        x_pos = self.offset_x + (self.col * self.dim)
        y_pos = self.offset_y + (self.row * self.dim)
        self.rect.center = (x_pos + self.dim // 2, y_pos + self.dim // 2)


tab = []
for row in range(8):
    cur = []
    for col in range(8):
        x_pos = offset_x + col * dim
        y_pos = offset_y + row * dim
        color = "white" if (row + col) % 2 == 0 else "black"
        patrat = square(color, x_pos, y_pos)
        cur.append(patrat)
    tab.append(cur)

timer = pygame.time.Clock()
fps = 60

allPiece = pygame.sprite.Group()


def setPieces():
    for col in range(8):
        pionN = Piece("black", "pion", "Asset/black-pawn.png", col, 1, offset_x, offset_y)
        pionA = Piece("white", "pion", "Asset/white-pawn.png", col, 6, offset_x, offset_y)
        allPiece.add(pionN)
        allPiece.add(pionA)
    for col in range(8):
        if col == 0 or col == 7:
            turaN = Piece("black", "tura", "Asset/black-rook.png", col, 0, offset_x, offset_y)
            turaA = Piece("white", "tura", "Asset/white-rook.png", col, 7, offset_x, offset_y)
            allPiece.add(turaN)
            allPiece.add(turaA)
        elif col == 1 or col == 6:
            calN = Piece("black", "cal", "Asset/black-knight.png", col, 0, offset_x, offset_y)
            calA = Piece("white", "cal", "Asset/white-knight.png", col, 7, offset_x, offset_y)
            allPiece.add(calN)
            allPiece.add(calA)
        elif col == 2 or col == 5:
            nebunN = Piece("black", "nebun", "Asset/black-bishop.png", col, 0, offset_x, offset_y)
            nebunA = Piece("white", "nebun", "Asset/white-bishop.png", col, 7, offset_x, offset_y)
            allPiece.add(nebunN)
            allPiece.add(nebunA)
        elif col == 4:
            regeN = Piece("black", "rege", "Asset/black-king.png", col, 0, offset_x, offset_y)
            regeA = Piece("white", "rege", "Asset/white-king.png", col, 7, offset_x, offset_y)
            allPiece.add(regeN)
            allPiece.add(regeA)
        elif col == 3:
            reginaN = Piece("black", "regina", "Asset/black-queen.png", col, 0, offset_x, offset_y)
            reginaA = Piece("white", "regina", "Asset/white-queen.png", col, 7, offset_x, offset_y)
            allPiece.add(reginaN)
            allPiece.add(reginaA)


def squareAttacked(col, row, byColor):
    for p in allPiece:
        if p.color != byColor:
            continue
        if p.piece_type == "pion":
            direction = -1 if byColor == "white" else 1
            if p.row + direction == row and abs(p.col - col) == 1:
                return True
        elif p.piece_type == "rege":
            if abs(p.col - col) <= 1 and abs(p.row - row) <= 1 and not (p.col == col and p.row == row):
                return True
        else:
            if checkMove(p, col, row, simulate=True):
                return True
    return False


def check(color):
    Reg = None
    for p in allPiece:
        if p.piece_type == "rege" and p.color == color:
            Reg = p
            break
    if Reg is None:
        return False
    enemy = "black" if color == "white" else "white"
    return squareAttacked(Reg.col, Reg.row, enemy)


def get_castling_rook(king, target_col, target_row):
    if king.moved or target_row != king.row:
        return None
    if target_col == king.col - 2:
        rook_col = 0
        empty_cols = (1, 2, 3)
        safe_cols = (king.col, king.col - 1, king.col - 2)
    elif target_col == king.col + 2:
        rook_col = 7
        empty_cols = (5, 6)
        safe_cols = (king.col, king.col + 1, king.col + 2)
    else:
        return None

    rook = None
    for p in allPiece:
        if p.row == king.row:
            if p.col in empty_cols:
                return None
            if p.col == rook_col and p.piece_type == "tura" and p.color == king.color and not p.moved:
                rook = p
    if rook is None:
        return None

    enemy = "black" if king.color == "white" else "white"
    if any(squareAttacked(c, king.row, enemy) for c in safe_cols):
        return None
    return rook


def checkMate(color):
    for p in list(allPiece):
        if p.color != color:
            continue
        for i in range(8):
            for j in range(8):
                if checkMove(p, i, j, simulate=True):
                    oldX, oldY = p.col, p.row
                    victim = None
                    for other in allPiece:
                        if other.col == i and other.row == j and other != p:
                            victim = other
                            break
                    if victim is None and p.piece_type == "pion" and oldX != i:
                        for other in allPiece:
                            if (
                                other.piece_type == "pion"
                                and other.color != color
                                and other.moved
                                and other.col == i
                                and other.row == oldY
                            ):
                                victim = other
                                break
                    if victim:
                        victim.kill()
                    p.col, p.row = i, j
                    safe = not check(color)
                    p.col, p.row = oldX, oldY
                    if victim:
                        allPiece.add(victim)
                    if safe:
                        return False
    return True


def update_game_status():
    global inCheck, mated, winner_msg, winner_rect
    inCheck = check(turn)
    if inCheck:
        check_sound.play()
    if checkMate(turn):
        mated = True
        if inCheck:
            winner_msg = blackWon if turn == "white" else whiteWon
        else:
            winner_msg = stalemateMsg
        winner_rect = winner_msg.get_rect(center=(width / 2, height / 2))


def checkMove(piece, col, row, simulate=False):
    if piece.col == col and piece.row == row:
        return False
    if piece.piece_type == "pion":
        if piece.color == "white":
            if abs(piece.col - col) == 1:
                if row == piece.row - 1:
                    target_occupied = False
                    for p in allPiece:
                        if p.row == row and p.col == col:
                            if p.color == "black":
                                return True
                            target_occupied = True
                    if not target_occupied:
                        for p in allPiece:
                            if p.piece_type == "pion" and p.color == "black" and p.moved and p.col == col and p.row == row + 1:
                                return True
                    return False
                return False
            elif piece.col == col:
                if piece.row == 6 and row in (5, 4):
                    for p in allPiece:
                        if p != piece and p.col == col and (p.row == row or (row == 4 and p.row == 5)):
                            return False
                    return True
                elif row == piece.row - 1:
                    for p in allPiece:
                        if p.col == col and p.row == row:
                            return False
                    return True
                return False
            return False
        else:
            if abs(piece.col - col) == 1:
                if row == piece.row + 1:
                    target_occupied = False
                    for p in allPiece:
                        if p.row == row and p.col == col:
                            if p.color == "white":
                                return True
                            target_occupied = True
                    if not target_occupied:
                        for p in allPiece:
                            if p.piece_type == "pion" and p.color == "white" and p.moved and p.col == col and p.row == row - 1:
                                return True
                    return False
                return False
            elif piece.col == col:
                if piece.row == 1 and row in (2, 3):
                    for p in allPiece:
                        if p != piece and p.col == col and (p.row == row or (row == 3 and p.row == 2)):
                            return False
                    return True
                elif row == piece.row + 1:
                    for p in allPiece:
                        if p.col == col and p.row == row:
                            return False
                    return True
                return False
            return False
    elif piece.piece_type == "tura":
        if piece.col == col:
            if row < piece.row:
                for p in allPiece:
                    if p.col == piece.col and p.row > row and p.row < piece.row:
                        return False
                    if p.row == row and p.col == col:
                        if p.color == piece.color:
                            return False
                return True
            if row > piece.row:
                for p in allPiece:
                    if p.col == piece.col and p.row > piece.row and p.row < row:
                        return False
                    if p.row == row and p.col == col:
                        if p.color == piece.color:
                            return False
                return True
        elif piece.row == row:
            if col < piece.col:
                for p in allPiece:
                    if p.row == piece.row and p.col > col and p.col < piece.col:
                        return False
                    if p.row == row and p.col == col:
                        if p.color == piece.color:
                            return False
                return True
            if col > piece.col:
                for p in allPiece:
                    if p.row == piece.row and p.col > piece.col and p.col < col:
                        return False
                    if p.row == row and p.col == col:
                        if p.color == piece.color:
                            return False
                return True
        return False
    elif piece.piece_type == "cal":
        xMove = abs(piece.col - col)
        yMove = abs(piece.row - row)
        if (xMove == 2 and yMove == 1) or (xMove == 1 and yMove == 2):
            for p in allPiece:
                if p.col == col and p.row == row:
                    if piece.color == p.color:
                        return False
                    else:
                        return True
            return True
        return False
    elif piece.piece_type == "nebun":
        maxrow = max(piece.row, row)
        maxcol = max(piece.col, col)
        minrow = min(piece.row, row)
        mincol = min(piece.col, col)
        if abs(piece.col - col) == abs(piece.row - row):
            for p in allPiece:
                if p.row < maxrow and p.row > minrow and p.col < maxcol and p.col > mincol:
                    if abs(piece.col - p.col) == abs(piece.row - p.row):
                        return False
                if p.row == row and p.col == col:
                    if p.color == piece.color:
                        return False
            return True
        return False
    elif piece.piece_type == "rege":
        if abs(piece.row - row) > 1 or abs(piece.col - col) > 1:
            if simulate:
                return False
            return get_castling_rook(piece, col, row) is not None
        for p in allPiece:
            if p.row == row and p.col == col:
                if p.color == piece.color:
                    return False
                else:
                    return True
        return True
    elif piece.piece_type == "regina":
        maxrow = max(piece.row, row)
        maxcol = max(piece.col, col)
        minrow = min(piece.row, row)
        mincol = min(piece.col, col)
        if abs(piece.col - col) == abs(piece.row - row):
            for p in allPiece:
                if p.row < maxrow and p.row > minrow and p.col < maxcol and p.col > mincol:
                    if abs(piece.col - p.col) == abs(piece.row - p.row):
                        return False
                if p.row == row and p.col == col:
                    if p.color == piece.color:
                        return False
            return True
        elif col == piece.col:
            for p in allPiece:
                if p.row < maxrow and p.row > minrow and p.col == piece.col:
                    return False
                if p.row == row and p.col == col:
                    if p.color == piece.color:
                        return False
            return True
        elif row == piece.row:
            for p in allPiece:
                if p.col < maxcol and p.col > mincol and p.row == piece.row:
                    return False
                if p.row == row and p.col == col:
                    if p.color == piece.color:
                        return False
            return True
        return False
    return False


def rebuild_layout():
    global dim, offset_x, offset_y, box, chBox, endBox, rstBox, width, height
    global glow_surface, promo_overlay, winner_rect, wt_rect, wt_bg_rect, bt_rect, bt_bg_rect
    dim = min(width, height) / 12
    offset_x = (width - dim * 8) / 2
    offset_y = (height - dim * 8) / 2
    box.center = (width / 2, offset_y / 2)
    chBox.center = (width / 2, offset_y / 2 * 1.5)
    endBox.center = (width / 2, height / 2)
    rstBox.center = (width / 2, offset_y / 2)

    build_label_rects()
    build_menu_assets()
    glow_surface = build_glow_surface((width, height), (255, 0, 0), glow_thickness=75)
    promo_overlay = build_promo_overlay((width, height))

    if winner_msg is not None:
        winner_rect = winner_msg.get_rect(center=(width / 2, height / 2))
    if wt_surf is not None:
        wt_rect = wt_surf.get_rect(bottomright=(offset_x + dim * 10, offset_y + dim * 8))
        wt_bg_rect = wt_rect.inflate(20, 10)
    if bt_surf is not None:
        bt_rect = bt_surf.get_rect(topright=(offset_x + dim * 10, offset_y))
        bt_bg_rect = bt_rect.inflate(20, 10)

    for r in range(8):
        for c in range(8):
            sq = tab[r][c]
            sq.surf = pygame.Surface((dim, dim))
            sq.resetColor()
            sq.rect.topleft = (offset_x + c * dim, offset_y + r * dim)
    for p in allPiece:
        p.dim = dim
        p.offset_x = offset_x
        p.offset_y = offset_y
        p.image = pygame.transform.scale(load_image(p.image_path), (int(dim), int(dim)))
        p.rect = p.image.get_rect()
        p.updatePosition()


def drawPromotionMenu(color):
    screen.blit(promo_overlay, (0, 0))
    box_w, box_h = 500, 160
    box_x = width // 2 - box_w // 2
    box_y = height // 2 - box_h // 2
    pygame.draw.rect(screen, (240, 235, 220), (box_x, box_y, box_w, box_h), border_radius=16)
    pygame.draw.rect(screen, (100, 100, 100), (box_x, box_y, box_w, box_h), width=2, border_radius=16)
    screen.blit(promo_label, (box_x + box_w // 2 - promo_label.get_width() // 2, box_y + 10))
    for i, img in enumerate(PROMO_IMAGES[color]):
        ix = box_x + 20 + i * 115
        iy = box_y + 65
        screen.blit(img, (ix, iy))


def format_time(seconds):
    seconds = max(0, int(seconds))
    m, s = divmod(seconds, 60)
    return f"{m:02d}:{s:02d}"


def get_menu_button_rects():
    btn_w = int(width * 0.28)
    btn_h = int(height * 0.10)
    total_w = btn_w * 3 + int(width * 0.04) * 2
    start_x = width // 2 - total_w // 2
    btn_y = int(height * 0.52)
    rects = []
    for i in range(3):
        x = start_x + i * (btn_w + int(width * 0.04))
        rects.append(pygame.Rect(x, btn_y, btn_w, btn_h))
    return rects


def draw_menu(hovered_index):
    screen.fill((30, 35, 50))
    tile = int(min(width, height) * 0.06)
    for r in range(height // tile + 1):
        for c in range(width // tile + 1):
            if (r + c) % 2 == 0:
                pygame.draw.rect(screen, (38, 44, 62), (c * tile, r * tile, tile, tile))
    panel_w = int(width * 0.55)
    panel_h = int(height * 0.22)
    panel_x = width // 2 - panel_w // 2
    panel_y = int(height * 0.14)
    pygame.draw.rect(screen, (50, 57, 80), (panel_x, panel_y, panel_w, panel_h), border_radius=24)
    pygame.draw.rect(screen, (180, 160, 100), (panel_x, panel_y, panel_w, panel_h), width=3, border_radius=24)
    screen.blit(menu_title, (width // 2 - menu_title.get_width() // 2, panel_y + 20))
    screen.blit(menu_subtitle, (width // 2 - menu_subtitle.get_width() // 2, panel_y + panel_h - 55))
    if menu_bk is not None and menu_wk is not None:
        screen.blit(menu_bk, (panel_x + 20, panel_y + 18))
        screen.blit(menu_wk, (panel_x + panel_w - menu_wk.get_width() - 20, panel_y + 18))
    rects = get_menu_button_rects()
    for i, rect in enumerate(rects):
        is_hov = (i == hovered_index)
        shadow_rect = rect.move(4, 6)
        pygame.draw.rect(screen, (10, 10, 20), shadow_rect, border_radius=18)
        if is_hov:
            bg_color = (180, 155, 80)
            border_color = (240, 210, 120)
            lbl = menu_btn_surfs[i]["lbl_hov"]
            sub = menu_btn_surfs[i]["sub_hov"]
        else:
            bg_color = (55, 63, 88)
            border_color = (120, 110, 70)
            lbl = menu_btn_surfs[i]["lbl_norm"]
            sub = menu_btn_surfs[i]["sub_norm"]
        pygame.draw.rect(screen, bg_color, rect, border_radius=18)
        pygame.draw.rect(screen, border_color, rect, width=3, border_radius=18)
        screen.blit(lbl, (rect.centerx - lbl.get_width() // 2, rect.top + int(rect.height * 0.15)))
        screen.blit(sub, (rect.centerx - sub.get_width() // 2, rect.top + int(rect.height * 0.58)))
    screen.blit(menu_hint, (width // 2 - menu_hint.get_width() // 2, int(height * 0.72)))


def reset_game(time):
    global turn, selectedPiece, squareSel, previousPiece, inCheck, mated, dragging
    global original_col, original_row, promoting, promotionPawn, promotionColor
    global white_time, black_time, last_tick, time_out, in_menu
    global winner_msg, winner_rect, last_white_sec, last_black_sec
    turn = "white"
    CLOCK_TIME = time
    inCheck = False
    mated = False
    winner_msg = None
    winner_rect = None
    promoting = False
    promotionPawn = None
    promotionColor = None
    if squareSel is not None:
        squareSel.resetColor()
    squareSel = None
    selectedPiece = None
    previousPiece = None
    dragging = False
    in_menu = False
    original_col = 0
    original_row = 0
    white_time = CLOCK_TIME
    black_time = CLOCK_TIME
    last_white_sec = None
    last_black_sec = None
    last_tick = pygame.time.get_ticks()
    time_out = None
    allPiece.empty()
    setPieces()


turn = "white"
inCheck = False
mated = False
winner_msg = None
winner_rect = None
squareSel = None
selectedPiece = None
previousPiece = None
dragging = False
original_col = 0
original_row = 0
promoting = False
promotionPawn = None
promotionColor = None
running = True
in_menu = True
setPieces()

while running:
    mouse_pos = pygame.mouse.get_pos()
    screen.fill((141, 177, 235))
    now = pygame.time.get_ticks()
    dt = (now - last_tick) / 1000.0
    last_tick = now

    if in_menu:
        btn_rects = get_menu_button_rects()
        hovered = None
        for i, r in enumerate(btn_rects):
            if r.collidepoint(mouse_pos):
                hovered = i
                break
        draw_menu(hovered)

        for event in pygame.event.get():
            if event.type == pygame.QUIT:
                running = False
            elif event.type in (pygame.VIDEORESIZE, pygame.WINDOWRESIZED):
                width, height = screen.get_size()
                rebuild_layout()
            elif event.type == pygame.MOUSEBUTTONDOWN:
                for i, r in enumerate(btn_rects):
                    if r.collidepoint(mouse_pos):
                        reset_game(TIME_OPTIONS[i][2])
                        break

        pygame.display.flip()
        timer.tick(fps)
        continue

    if not mated and not promoting and time_out is None:
        if turn == "white":
            white_time -= dt
            if white_time <= 0:
                white_time = 0
                time_out = "white"
                mated = True
                winner_msg = hugeFont.render("Black wins on time!", True, (0, 0, 0))
                winner_rect = winner_msg.get_rect(center=(width / 2, height / 2))
        else:
            black_time -= dt
            if black_time <= 0:
                black_time = 0
                time_out = "black"
                mated = True
                winner_msg = hugeFont.render("White wins on time!", True, (0, 0, 0))
                winner_rect = winner_msg.get_rect(center=(width / 2, height / 2))

    if mated:
        screen.fill((247, 228, 228))
        screen.blit(winner_msg, winner_rect)
        screen.blit(rst, rstBox)
    else:
        if inCheck:
            screen.blit(glow_surface, (0, 0))
            screen.blit(ch, chBox)

        for row in tab:
            for sq in row:
                screen.blit(sq.surf, sq.rect)

        for i in range(8):
            screen.blit(col_labels[i], col_label_rects[i])
            screen.blit(row_labels[i], row_label_rects[i])

        allPiece.draw(screen)

        cur_white_sec = max(0, int(white_time))
        if cur_white_sec != last_white_sec or wt_surf is None:
            last_white_sec = cur_white_sec
            wt_surf = font.render(format_time(cur_white_sec), True, (0, 0, 0))
            wt_rect = wt_surf.get_rect(bottomright=(offset_x + dim * 10, offset_y + dim * 8))
            wt_bg_rect = wt_rect.inflate(20, 10)

        cur_black_sec = max(0, int(black_time))
        if cur_black_sec != last_black_sec or bt_surf is None:
            last_black_sec = cur_black_sec
            bt_surf = font.render(format_time(cur_black_sec), True, (255, 255, 255))
            bt_rect = bt_surf.get_rect(topright=(offset_x + dim * 10, offset_y))
            bt_bg_rect = bt_rect.inflate(20, 10)

        clock_bg_white = (255, 255, 255) if turn == "white" else (180, 180, 180)
        clock_bg_black = (50, 50, 50) if turn == "black" else (120, 120, 120)
        pygame.draw.rect(screen, clock_bg_white, wt_bg_rect, border_radius=8)
        screen.blit(wt_surf, wt_rect)
        pygame.draw.rect(screen, clock_bg_black, bt_bg_rect, border_radius=8)
        screen.blit(bt_surf, bt_rect)

        screen.blit(whiteTurn if turn == "white" else blackTurn, box)

    for event in pygame.event.get():
        attempt_move = False
        targetCol = -1
        targetRow = -1
        if event.type == pygame.QUIT:
            running = False
        elif event.type == pygame.KEYDOWN:
            if event.key == pygame.K_r and mated:
                in_menu = True
        elif event.type == pygame.MOUSEBUTTONDOWN:
            (x, y) = pygame.mouse.get_pos()
            if promoting:
                box_x = width // 2 - 250
                box_y = height // 2 - 80
                for i, piece_type in enumerate(PROMO_OPTIONS):
                    ix = box_x + 20 + i * 115
                    iy = box_y + 65
                    if ix <= x <= ix + 80 and iy <= y <= iy + 80:
                        img_path = PROMO_PATHS[promotionColor][i]
                        col = promotionPawn.col
                        row = promotionPawn.row
                        promotionPawn.kill()
                        newPiece = Piece(promotionColor, piece_type, img_path, col, row, offset_x, offset_y)
                        newPiece.moved = True
                        allPiece.add(newPiece)
                        turn = "black" if promotionColor == "white" else "white"
                        promoting = False
                        promotionPawn = None
                        promotionColor = None
                        update_game_status()
                        break
                continue
            if mated:
                continue
            if offset_x <= x < width - offset_x and offset_y <= y < height - offset_y:
                clickedCol = int((x - offset_x) // dim)
                clickedRow = int((y - offset_y) // dim)
                if selectedPiece is not None and not dragging:
                    clicked_own_piece = any(
                        p.col == clickedCol and p.row == clickedRow and p.color == turn
                        for p in allPiece
                    )
                    if not clicked_own_piece:
                        attempt_move = True
                        targetCol = clickedCol
                        targetRow = clickedRow
                    else:
                        selectedPiece = None
                if not attempt_move:
                    for p in allPiece:
                        if p.col == clickedCol and p.row == clickedRow and p.color == turn:
                            selectedPiece = p
                            dragging = True
                            original_col = p.col
                            original_row = p.row
                            if squareSel is not None:
                                squareSel.resetColor()
                            squareSel = tab[clickedRow][clickedCol]
                            squareSel.updateColor()
                            break
        elif event.type == pygame.MOUSEMOTION:
            if dragging and selectedPiece is not None:
                selectedPiece.rect.center = pygame.mouse.get_pos()
        elif event.type == pygame.MOUSEBUTTONUP:
            if dragging and selectedPiece is not None:
                dragging = False
                (x, y) = pygame.mouse.get_pos()
                if offset_x <= x < width - offset_x and offset_y <= y < height - offset_y:
                    releasedCol = int((x - offset_x) // dim)
                    releasedRow = int((y - offset_y) // dim)
                    if releasedCol == original_col and releasedRow == original_row:
                        selectedPiece.updatePosition()
                    else:
                        attempt_move = True
                        targetCol = releasedCol
                        targetRow = releasedRow
                else:
                    selectedPiece.col = original_col
                    selectedPiece.row = original_row
                    selectedPiece.updatePosition()
                    selectedPiece = None
                    if squareSel is not None:
                        squareSel.resetColor()
                        squareSel = None
        elif event.type in (pygame.VIDEORESIZE, pygame.WINDOWRESIZED):
            width, height = screen.get_size()
            rebuild_layout()

        if attempt_move and selectedPiece is not None:
            if checkMove(selectedPiece, targetCol, targetRow):
                castling_rook = None
                if selectedPiece.piece_type == "rege" and abs(targetCol - original_col) == 2:
                    castling_rook = get_castling_rook(selectedPiece, targetCol, targetRow)

                captured = None
                for p in allPiece:
                    if p.col == targetCol and p.row == targetRow and p != selectedPiece:
                        captured = p
                        break

                if selectedPiece.piece_type == "pion" and original_col != targetCol and captured is None:
                    for p in allPiece:
                        if (
                            p.piece_type == "pion"
                            and p.color != turn
                            and p.moved
                            and p.col == targetCol
                            and p.row == original_row
                        ):
                            captured = p
                            break

                if captured:
                    captured.kill()
                selectedPiece.col = targetCol
                selectedPiece.row = targetRow

                if check(turn):
                    selectedPiece.col = original_col
                    selectedPiece.row = original_row
                    selectedPiece.updatePosition()
                    if captured:
                        allPiece.add(captured)
                    selectedPiece = None
                    if squareSel is not None:
                        squareSel.resetColor()
                        squareSel = None
                    continue

                if castling_rook is not None:
                    castling_rook.col = 3 if targetCol == original_col - 2 else 5
                    castling_rook.moved = True
                    castling_rook.updatePosition()

                selectedPiece.updatePosition()
                move_sound.play()

                if previousPiece is not None and previousPiece.piece_type == "pion":
                    previousPiece.moved = False

                if selectedPiece.piece_type == "pion" and abs(targetRow - original_row) == 2:
                    selectedPiece.moved = True
                elif selectedPiece.piece_type in ("rege", "tura"):
                    selectedPiece.moved = True

                previousPiece = selectedPiece

                if selectedPiece.piece_type == "pion":
                    if (selectedPiece.color == "white" and selectedPiece.row == 0) or (selectedPiece.color == "black" and selectedPiece.row == 7):
                        promoting = True
                        promotionPawn = selectedPiece
                        promotionColor = selectedPiece.color

                if not promoting:
                    turn = "black" if turn == "white" else "white"
                    update_game_status()

                selectedPiece = None
                if squareSel is not None:
                    squareSel.resetColor()
                    squareSel = None
            else:
                selectedPiece.col = original_col
                selectedPiece.row = original_row
                selectedPiece.updatePosition()
                selectedPiece = None
                if squareSel is not None:
                    squareSel.resetColor()
                    squareSel = None

    if promoting:
        drawPromotionMenu(promotionColor)

    pygame.display.flip()
    timer.tick(fps)