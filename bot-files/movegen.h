#ifndef MOVEGEN_H
#define MOVEGEN_H

#include "board.h"

#define MAX_MOVES 256

static const int MG_KNIGHT_DR[8] = { -2, -2, -1, -1,  1,  1,  2,  2 };
static const int MG_KNIGHT_DC[8] = { -1,  1, -2,  2, -2,  2, -1,  1 };
static const int MG_ALL_DR[8]    = { -1,  1,  0,  0, -1, -1,  1,  1 };
static const int MG_ALL_DC[8]    = {  0,  0, -1,  1, -1,  1, -1,  1 };
static const int MG_KING_DR[8]   = { -1, -1, -1,  0,  0,  1,  1,  1 };
static const int MG_KING_DC[8]   = { -1,  0,  1, -1,  1, -1,  0,  1 };

static int is_square_attacked(const Board *b, int sq, int by_side) {
    int r = sq >> 3;
    int c = sq & 7;

    int p_dir = (by_side == WHITE) ? 1 : -1;
    int pr = r + p_dir;
    int8_t e_pawn = make_piece(by_side, PAWN);
    if (pr >= 0 && pr < 8) {
        if (c > 0 && b->sq[pr * 8 + c - 1] == e_pawn) return 1;
        if (c < 7 && b->sq[pr * 8 + c + 1] == e_pawn) return 1;
    }

    int8_t e_knight = make_piece(by_side, KNIGHT);
    for (int i = 0; i < 8; i++) {
        int nr = r + MG_KNIGHT_DR[i];
        int nc = c + MG_KNIGHT_DC[i];
        if (nr >= 0 && nr < 8 && nc >= 0 && nc < 8 && b->sq[nr * 8 + nc] == e_knight) {
            return 1;
        }
    }

    int8_t e_king = make_piece(by_side, KING);
    for (int i = 0; i < 8; i++) {
        int nr = r + MG_KING_DR[i];
        int nc = c + MG_KING_DC[i];
        if (nr >= 0 && nr < 8 && nc >= 0 && nc < 8 && b->sq[nr * 8 + nc] == e_king) {
            return 1;
        }
    }

    int8_t e_rook   = make_piece(by_side, ROOK);
    int8_t e_bishop = make_piece(by_side, BISHOP);
    int8_t e_queen  = make_piece(by_side, QUEEN);
    for (int d = 0; d < 8; d++) {
        int nr = r + MG_ALL_DR[d];
        int nc = c + MG_ALL_DC[d];
        int8_t slider = (d < 4) ? e_rook : e_bishop;
        while (nr >= 0 && nr < 8 && nc >= 0 && nc < 8) {
            int8_t p = b->sq[nr * 8 + nc];
            if (p != EMPTY) {
                if (p == slider || p == e_queen) return 1;
                break;
            }
            nr += MG_ALL_DR[d];
            nc += MG_ALL_DC[d];
        }
    }

    return 0;
}

static inline int in_check(const Board *b, int side) {
    return is_square_attacked(b, b->king_sq[side], side ^ 1);
}

static inline void push_move(Move *list, int *count, int from, int to, int promo, int flags) {
    if (*count < MAX_MOVES) {
        list[*count].from  = (uint8_t)from;
        list[*count].to    = (uint8_t)to;
        list[*count].promo = (uint8_t)promo;
        list[*count].flags = (uint8_t)flags;
        (*count)++;
    }
}

static void push_pawn_move(Move *list, int *count, int from, int to, int promo_row, int flags) {
    if ((to >> 3) == promo_row) {
        push_move(list, count, from, to, QUEEN,  flags);
        push_move(list, count, from, to, ROOK,   flags);
        push_move(list, count, from, to, BISHOP, flags);
        push_move(list, count, from, to, KNIGHT, flags);
    } else {
        push_move(list, count, from, to, 0, flags);
    }
}

static int generate_moves(const Board *b, Move *list, int captures_only) {
    int count = 0;
    int us = b->side;
    int them = us ^ 1;

    for (int sq = 0; sq < 64; sq++) {
        int8_t p = b->sq[sq];
        if (p == EMPTY || piece_side(p) != us) continue;

        int r = sq >> 3;
        int c = sq & 7;
        int pt = piece_type(p);

        if (pt == PAWN) {
            int dir = (us == WHITE) ? -1 : 1;
            int start_row = (us == WHITE) ? 6 : 1;
            int promo_row = (us == WHITE) ? 0 : 7;
            int nr = r + dir;

            if (nr >= 0 && nr < 8) {
                int fwd = nr * 8 + c;
                if (b->sq[fwd] == EMPTY) {
                    if (!captures_only || nr == promo_row) {
                        push_pawn_move(list, &count, sq, fwd, promo_row, FLAG_NONE);
                    }
                    if (!captures_only && r == start_row) {
                        int fwd2 = (r + 2 * dir) * 8 + c;
                        if (b->sq[fwd2] == EMPTY) {
                            push_move(list, &count, sq, fwd2, 0, FLAG_DOUBLE);
                        }
                    }
                }

                for (int dc = -1; dc <= 1; dc += 2) {
                    int nc = c + dc;
                    if (nc < 0 || nc > 7) continue;
                    int to = nr * 8 + nc;
                    if (b->sq[to] != EMPTY && piece_side(b->sq[to]) == them) {
                        push_pawn_move(list, &count, sq, to, promo_row, FLAG_CAPTURE);
                    } else if (to == b->ep_sq) {
                        push_move(list, &count, sq, to, 0, FLAG_CAPTURE | FLAG_EP);
                    }
                }
            }
        } else if (pt == KNIGHT) {
            for (int i = 0; i < 8; i++) {
                int nr = r + MG_KNIGHT_DR[i];
                int nc = c + MG_KNIGHT_DC[i];
                if (nr < 0 || nr >= 8 || nc < 0 || nc >= 8) continue;
                int to = nr * 8 + nc;
                if (b->sq[to] == EMPTY) {
                    if (!captures_only) push_move(list, &count, sq, to, 0, FLAG_NONE);
                } else if (piece_side(b->sq[to]) == them) {
                    push_move(list, &count, sq, to, 0, FLAG_CAPTURE);
                }
            }
        } else if (pt == KING) {
            for (int i = 0; i < 8; i++) {
                int nr = r + MG_KING_DR[i];
                int nc = c + MG_KING_DC[i];
                if (nr < 0 || nr >= 8 || nc < 0 || nc >= 8) continue;
                int to = nr * 8 + nc;
                if (b->sq[to] == EMPTY) {
                    if (!captures_only) push_move(list, &count, sq, to, 0, FLAG_NONE);
                } else if (piece_side(b->sq[to]) == them) {
                    push_move(list, &count, sq, to, 0, FLAG_CAPTURE);
                }
            }

            if (!captures_only) {
                if (us == WHITE && sq == 60) {
                    if ((b->castling & WK_CASTLE) &&
                        b->sq[63] == ROOK &&
                        b->sq[61] == EMPTY && b->sq[62] == EMPTY &&
                        !is_square_attacked(b, 60, BLACK) &&
                        !is_square_attacked(b, 61, BLACK) &&
                        !is_square_attacked(b, 62, BLACK)) {
                        push_move(list, &count, 60, 62, 0, FLAG_CASTLE);
                    }
                    if ((b->castling & WQ_CASTLE) &&
                        b->sq[56] == ROOK &&
                        b->sq[57] == EMPTY && b->sq[58] == EMPTY && b->sq[59] == EMPTY &&
                        !is_square_attacked(b, 60, BLACK) &&
                        !is_square_attacked(b, 59, BLACK) &&
                        !is_square_attacked(b, 58, BLACK)) {
                        push_move(list, &count, 60, 58, 0, FLAG_CASTLE);
                    }
                } else if (us == BLACK && sq == 4) {
                    if ((b->castling & BK_CASTLE) &&
                        b->sq[7] == -ROOK &&
                        b->sq[5] == EMPTY && b->sq[6] == EMPTY &&
                        !is_square_attacked(b, 4, WHITE) &&
                        !is_square_attacked(b, 5, WHITE) &&
                        !is_square_attacked(b, 6, WHITE)) {
                        push_move(list, &count, 4, 6, 0, FLAG_CASTLE);
                    }
                    if ((b->castling & BQ_CASTLE) &&
                        b->sq[0] == -ROOK &&
                        b->sq[1] == EMPTY && b->sq[2] == EMPTY && b->sq[3] == EMPTY &&
                        !is_square_attacked(b, 4, WHITE) &&
                        !is_square_attacked(b, 3, WHITE) &&
                        !is_square_attacked(b, 2, WHITE)) {
                        push_move(list, &count, 4, 2, 0, FLAG_CASTLE);
                    }
                }
            }
        } else {
            int d_start = (pt == BISHOP) ? 4 : 0;
            int d_end   = (pt == ROOK)   ? 4 : 8;
            for (int d = d_start; d < d_end; d++) {
                int nr = r + MG_ALL_DR[d];
                int nc = c + MG_ALL_DC[d];
                while (nr >= 0 && nr < 8 && nc >= 0 && nc < 8) {
                    int to = nr * 8 + nc;
                    if (b->sq[to] == EMPTY) {
                        if (!captures_only) push_move(list, &count, sq, to, 0, FLAG_NONE);
                    } else {
                        if (piece_side(b->sq[to]) == them) {
                            push_move(list, &count, sq, to, 0, FLAG_CAPTURE);
                        }
                        break;
                    }
                    nr += MG_ALL_DR[d];
                    nc += MG_ALL_DC[d];
                }
            }
        }
    }

    return count;
}

#endif
