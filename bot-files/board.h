#ifndef BOARD_H
#define BOARD_H

#include <stdint.h>
#include <stdlib.h>
#include <string.h>

enum { EMPTY = 0, PAWN = 1, KNIGHT = 2, BISHOP = 3, ROOK = 4, QUEEN = 5, KING = 6 };
enum { WHITE = 0, BLACK = 1 };

enum {
    WK_CASTLE = 1,
    WQ_CASTLE = 2,
    BK_CASTLE = 4,
    BQ_CASTLE = 8
};

enum {
    FLAG_NONE    = 0,
    FLAG_CAPTURE = 1,
    FLAG_EP      = 2,
    FLAG_CASTLE  = 4,
    FLAG_DOUBLE  = 8
};

typedef struct {
    uint8_t from;
    uint8_t to;
    uint8_t promo;
    uint8_t flags;
} Move;

typedef struct {
    int8_t  captured;
    int8_t  moved_piece;
    uint8_t castling;
    int8_t  ep_sq;
    int     halfmove;
    uint64_t hash;
} Undo;

typedef struct {
    int8_t  sq[64];
    int     side;
    uint8_t castling;
    int8_t  ep_sq;
    int     halfmove;
    int     fullmove;
    int8_t  king_sq[2];
    uint64_t hash;
} Board;

static inline int piece_type(int8_t p) {
    return p < 0 ? -p : p;
}

static inline int piece_side(int8_t p) {
    return p > 0 ? WHITE : BLACK;
}

static inline int8_t make_piece(int side, int type) {
    return (int8_t)(side == WHITE ? type : -type);
}

static uint64_t Z_PIECE[12][64];
static uint64_t Z_SIDE;
static uint64_t Z_CASTLE[16];
static uint64_t Z_EP[8];

static inline int piece_index(int8_t p) {
    return piece_side(p) * 6 + (piece_type(p) - 1);
}

static uint64_t splitmix64(uint64_t *state) {
    uint64_t z = (*state += 0x9e3779b97f4a7c15ULL);
    z = (z ^ (z >> 30)) * 0xbf58476d1ce4e5b9ULL;
    z = (z ^ (z >> 27)) * 0x94d049bb133111ebULL;
    return z ^ (z >> 31);
}

static void init_zobrist(void) {
    uint64_t seed = 0x123456789abcdef0ULL;
    for (int p = 0; p < 12; p++) {
        for (int sq = 0; sq < 64; sq++) {
            Z_PIECE[p][sq] = splitmix64(&seed);
        }
    }
    Z_SIDE = splitmix64(&seed);
    for (int i = 0; i < 16; i++) {
        Z_CASTLE[i] = splitmix64(&seed);
    }
    for (int f = 0; f < 8; f++) {
        Z_EP[f] = splitmix64(&seed);
    }
}

static uint64_t compute_hash(const Board *b) {
    uint64_t h = 0;
    for (int sq = 0; sq < 64; sq++) {
        int8_t p = b->sq[sq];
        if (p != EMPTY) {
            h ^= Z_PIECE[piece_index(p)][sq];
        }
    }
    if (b->side == BLACK) h ^= Z_SIDE;
    h ^= Z_CASTLE[b->castling];
    if (b->ep_sq >= 0) h ^= Z_EP[b->ep_sq & 7];
    return h;
}

static uint8_t castle_mask_for(int sq) {
    switch (sq) {
        case 0:  return (uint8_t)(15 ^ BQ_CASTLE);
        case 4:  return (uint8_t)(15 ^ (BK_CASTLE | BQ_CASTLE));
        case 7:  return (uint8_t)(15 ^ BK_CASTLE);
        case 56: return (uint8_t)(15 ^ WQ_CASTLE);
        case 60: return (uint8_t)(15 ^ (WK_CASTLE | WQ_CASTLE));
        case 63: return (uint8_t)(15 ^ WK_CASTLE);
        default: return 15;
    }
}

static int parse_fen(Board *b, const char *fen) {
    memset(b, 0, sizeof(*b));
    b->ep_sq = -1;
    b->king_sq[WHITE] = -1;
    b->king_sq[BLACK] = -1;
    b->fullmove = 1;

    const char *p = fen;
    while (*p == ' ') p++;

    int r = 0, c = 0;
    while (*p && *p != ' ') {
        if (*p == '/') {
            if (c != 8 || r >= 7) return 0;
            r++;
            c = 0;
        } else if (*p >= '1' && *p <= '8') {
            c += *p - '0';
            if (c > 8) return 0;
        } else {
            int8_t val = 0;
            switch (*p) {
                case 'P': val =  PAWN;   break;
                case 'N': val =  KNIGHT; break;
                case 'B': val =  BISHOP; break;
                case 'R': val =  ROOK;   break;
                case 'Q': val =  QUEEN;  break;
                case 'K': val =  KING;   break;
                case 'p': val = -PAWN;   break;
                case 'n': val = -KNIGHT; break;
                case 'b': val = -BISHOP; break;
                case 'r': val = -ROOK;   break;
                case 'q': val = -QUEEN;  break;
                case 'k': val = -KING;   break;
                default:  return 0;
            }
            if (r >= 8 || c >= 8) return 0;
            int sq = r * 8 + c;
            b->sq[sq] = val;
            if (val == KING)  b->king_sq[WHITE] = (int8_t)sq;
            if (val == -KING) b->king_sq[BLACK] = (int8_t)sq;
            c++;
        }
        p++;
    }
    if (r != 7 || c != 8) return 0;

    while (*p == ' ') p++;
    if (*p == 'w')      b->side = WHITE;
    else if (*p == 'b') b->side = BLACK;
    else return 0;
    p++;

    while (*p == ' ') p++;
    if (*p == '\0')
    {
        b->hash=compute_hash(b);
        return b->king_sq[WHITE] >= 0 && b->king_sq[BLACK] >= 0;
    }

    while (*p && *p != ' ') {
        switch (*p) {
            case 'K': b->castling |= WK_CASTLE; break;
            case 'Q': b->castling |= WQ_CASTLE; break;
            case 'k': b->castling |= BK_CASTLE; break;
            case 'q': b->castling |= BQ_CASTLE; break;
            case '-': break;
            default:  return 0;
        }
        p++;
    }

    while (*p == ' ') p++;
    if (*p == '-') {
        b->ep_sq = -1;
        p++;
    } else if (p[0] >= 'a' && p[0] <= 'h' && p[1] >= '1' && p[1] <= '8') {
        int ec = p[0] - 'a';
        int er = '8' - p[1];
        b->ep_sq = (int8_t)(er * 8 + ec);
        p += 2;
    }

    while (*p == ' ') p++;
    if (*p) {
        char *end = NULL;
        b->halfmove = (int)strtol(p, &end, 10);
        p = end;
    }

    while (*p == ' ') p++;
    if (*p) {
        char *end = NULL;
        b->fullmove = (int)strtol(p, &end, 10);
    }
    b->hash = compute_hash(b);
    return b->king_sq[WHITE] >= 0 && b->king_sq[BLACK] >= 0;
}

static void make_move(Board *b, Move m, Undo *u) {
    int us = b->side;
    int8_t moved = b->sq[m.from];
    uint64_t h = b->hash;

    u->moved_piece = moved;
    u->castling = b->castling;
    u->ep_sq = b->ep_sq;
    u->halfmove = b->halfmove;
    u->hash = h;

    if (b->ep_sq >= 0) h ^= Z_EP[b->ep_sq & 7];
    h ^= Z_CASTLE[b->castling];

    if (m.flags & FLAG_EP) {
        int cap_sq = (us == WHITE) ? (m.to + 8) : (m.to - 8);
        u->captured = b->sq[cap_sq];
        h ^= Z_PIECE[piece_index(u->captured)][cap_sq];
        b->sq[cap_sq] = EMPTY;
    } else {
        u->captured = b->sq[m.to];
        if (u->captured != EMPTY) {
            h ^= Z_PIECE[piece_index(u->captured)][m.to];
        }
    }

    h ^= Z_PIECE[piece_index(moved)][m.from];
    b->sq[m.from] = EMPTY;

    int8_t placed = m.promo ? make_piece(us, m.promo) : moved;
    b->sq[m.to] = placed;
    h ^= Z_PIECE[piece_index(placed)][m.to];

    if (m.flags & FLAG_CASTLE) {
        switch (m.to) {
            case 62: {
                int8_t r = b->sq[63];
                h ^= Z_PIECE[piece_index(r)][63] ^ Z_PIECE[piece_index(r)][61];
                b->sq[61] = r; b->sq[63] = EMPTY;
                break;
            }
            case 58: {
                int8_t r = b->sq[56];
                h ^= Z_PIECE[piece_index(r)][56] ^ Z_PIECE[piece_index(r)][59];
                b->sq[59] = r; b->sq[56] = EMPTY;
                break;
            }
            case 6: {
                int8_t r = b->sq[7];
                h ^= Z_PIECE[piece_index(r)][7] ^ Z_PIECE[piece_index(r)][5];
                b->sq[5] = r; b->sq[7] = EMPTY;
                break;
            }
            case 2: {
                int8_t r = b->sq[0];
                h ^= Z_PIECE[piece_index(r)][0] ^ Z_PIECE[piece_index(r)][3];
                b->sq[3] = r; b->sq[0] = EMPTY;
                break;
            }
            default: break;
        }
    }

    if (piece_type(moved) == KING) {
        b->king_sq[us] = (int8_t)m.to;
    }

    b->castling &= (uint8_t)(castle_mask_for(m.from) & castle_mask_for(m.to));
    h ^= Z_CASTLE[b->castling];

    b->ep_sq = (m.flags & FLAG_DOUBLE) ? (int8_t)((m.from + m.to) / 2) : -1;
    if (b->ep_sq >= 0) h ^= Z_EP[b->ep_sq & 7];

    if (piece_type(moved) == PAWN || u->captured != EMPTY) {
        b->halfmove = 0;
    } else {
        b->halfmove++;
    }

    if (us == BLACK) b->fullmove++;
    b->side ^= 1;
    h ^= Z_SIDE;
    b->hash = h;
}

static void unmake_move(Board *b, Move m, const Undo *u) {
    b->side ^= 1;
    int us = b->side;

    if (us == BLACK) b->fullmove--;
    b->castling = u->castling;
    b->ep_sq = u->ep_sq;
    b->halfmove = u->halfmove;
    b->sq[m.from] = u->moved_piece;

    if (m.flags & FLAG_EP) {
        b->sq[m.to] = EMPTY;
        int cap_sq = (us == WHITE) ? (m.to + 8) : (m.to - 8);
        b->sq[cap_sq] = u->captured;
    } else {
        b->sq[m.to] = u->captured;
    }

    if (m.flags & FLAG_CASTLE) {
        switch (m.to) {
            case 62: b->sq[63] = b->sq[61]; b->sq[61] = EMPTY; break;
            case 58: b->sq[56] = b->sq[59]; b->sq[59] = EMPTY; break;
            case 6:  b->sq[7]  = b->sq[5];  b->sq[5]  = EMPTY; break;
            case 2:  b->sq[0]  = b->sq[3];  b->sq[3]  = EMPTY; break;
            default: break;
        }
    }

    if (piece_type(u->moved_piece) == KING) {
        b->king_sq[us] = (int8_t)m.from;
    }

    b->hash = u->hash;
}

static void move_to_uci(Move m, char out[6]) {
    static const char promos[] = { 0, 0, 'n', 'b', 'r', 'q', 0 };
    out[0] = (char)('a' + (m.from & 7));
    out[1] = (char)('8' - (m.from >> 3));
    out[2] = (char)('a' + (m.to & 7));
    out[3] = (char)('8' - (m.to >> 3));
    if (m.promo != 0) {
        out[4] = promos[m.promo];
        out[5] = '\0';
    } else {
        out[4] = '\0';
    }
}

#endif
