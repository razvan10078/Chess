#ifndef SEARCH_H
#define SEARCH_H

#include "board.h"
#include "movegen.h"
#include "eval.h"

#define SEARCH_INF  1000000
#define SEARCH_MATE 100000
#define MAX_PLY     64
#define MATE_BOUND  (SEARCH_MATE - MAX_PLY)

enum { TT_EXACT = 1, TT_LOWER = 2, TT_UPPER = 3 };

typedef struct {
    uint64_t key;
    int32_t  score;
    int8_t   depth;
    uint8_t  flag;
    uint16_t best_move;
} TTEntry;

#define TT_SIZE (1u << 19)
#define TT_MASK (TT_SIZE - 1)
static TTEntry tt[TT_SIZE];

static inline uint16_t pack_move(Move m) {
    return (uint16_t)(m.from | (m.to << 6) | (m.promo << 12));
}

static int score_to_tt(int score, int ply) {
    if (score >= MATE_BOUND)  return score + ply;
    if (score <= -MATE_BOUND) return score - ply;
    return score;
}

static int score_from_tt(int score, int ply) {
    if (score >= MATE_BOUND)  return score - ply;
    if (score <= -MATE_BOUND) return score + ply;
    return score;
}

static void tt_store(uint64_t key, int score, int depth, uint8_t flag, uint16_t best_move) {
    TTEntry *e = &tt[key & TT_MASK];
    if (e->flag == 0 || e->key != key) {
        if (e->flag == 0 || depth >= e->depth) {
            e->key = key;
            e->score = (int32_t)score;
            e->depth = (int8_t)depth;
            e->flag = flag;
            e->best_move = best_move;
        }
    } else if (depth >= e->depth || (flag == TT_EXACT && e->flag != TT_EXACT)) {
        e->score = (int32_t)score;
        e->depth = (int8_t)depth;
        e->flag = flag;
        if (best_move != 0) {
            e->best_move = best_move;
        }
    }
}

static const int MVV_VAL[7] = { 0, 100, 320, 330, 500, 900, 10000 };

static int score_move(const Board *b, Move m) {
    int score = 0;
    if (m.flags & FLAG_EP) {
        score = 10000 + MVV_VAL[PAWN] * 10 - MVV_VAL[PAWN];
    } else if (m.flags & FLAG_CAPTURE) {
        int victim = piece_type(b->sq[m.to]);
        int attacker = piece_type(b->sq[m.from]);
        score = 10000 + MVV_VAL[victim] * 10 - MVV_VAL[attacker];
    }
    if (m.promo != 0) {
        score += 9000 + MVV_VAL[m.promo];
    }
    return score;
}

static void pick_move(Move *moves, int *scores, int start, int count) {
    int best_idx = start;
    int best_score = scores[start];
    for (int i = start + 1; i < count; i++) {
        if (scores[i] > best_score) {
            best_score = scores[i];
            best_idx = i;
        }
    }
    if (best_idx != start) {
        Move tm = moves[start];
        moves[start] = moves[best_idx];
        moves[best_idx] = tm;

        int ts = scores[start];
        scores[start] = scores[best_idx];
        scores[best_idx] = ts;
    }
}

static int quiesce(Board *b, int alpha, int beta, int ply) {
    if (ply >= MAX_PLY) return evaluate(b);

    int stand_pat = evaluate(b);
    if (stand_pat >= beta) return beta;
    if (stand_pat > alpha) alpha = stand_pat;

    Move moves[MAX_MOVES];
    int scores[MAX_MOVES];
    int count = generate_moves(b, moves, 1);
    for (int i = 0; i < count; i++) {
        scores[i] = score_move(b, moves[i]);
    }

    Undo u;
    for (int i = 0; i < count; i++) {
        pick_move(moves, scores, i, count);
        make_move(b, moves[i], &u);
        if (in_check(b, b->side ^ 1)) {
            unmake_move(b, moves[i], &u);
            continue;
        }
        int score = -quiesce(b, -beta, -alpha, ply + 1);
        unmake_move(b, moves[i], &u);

        if (score >= beta) return beta;
        if (score > alpha) alpha = score;
    }

    return alpha;
}

static int negamax(Board *b, int depth, int alpha, int beta, int ply) {
    if (ply >= MAX_PLY) return evaluate(b);
    if (depth <= 0) return quiesce(b, alpha, beta, ply);

    int orig_alpha = alpha;
    TTEntry *e = &tt[b->hash & TT_MASK];
    uint16_t tt_move = 0;

    if (e->flag != 0 && e->key == b->hash) {
        tt_move = e->best_move;
        if (e->depth >= depth) {
            int sc = score_from_tt(e->score, ply);
            if (e->flag == TT_EXACT) return sc;
            if (e->flag == TT_LOWER && sc >= beta) return beta;
            if (e->flag == TT_UPPER && sc <= alpha) return alpha;
        }
    }

    Move moves[MAX_MOVES];
    int scores[MAX_MOVES];
    int count = generate_moves(b, moves, 0);
    for (int i = 0; i < count; i++) {
        scores[i] = (tt_move != 0 && pack_move(moves[i]) == tt_move)
                        ? 1000000
                        : score_move(b, moves[i]);
    }

    int legal = 0;
    uint16_t best_move = 0;
    Undo u;

    for (int i = 0; i < count; i++) {
        pick_move(moves, scores, i, count);
        make_move(b, moves[i], &u);
        if (in_check(b, b->side ^ 1)) {
            unmake_move(b, moves[i], &u);
            continue;
        }
        legal++;

        int score = -negamax(b, depth - 1, -beta, -alpha, ply + 1);
        unmake_move(b, moves[i], &u);

        if (score >= beta) {
            tt_store(b->hash, score_to_tt(beta, ply), depth, TT_LOWER, pack_move(moves[i]));
            return beta;
        }
        if (score > alpha) {
            alpha = score;
            best_move = pack_move(moves[i]);
        }
    }

    if (legal == 0) {
        return in_check(b, b->side) ? (-SEARCH_MATE + ply) : 0;
    }

    uint8_t flag = (alpha > orig_alpha) ? TT_EXACT : TT_UPPER;
    tt_store(b->hash, score_to_tt(alpha, ply), depth, flag, best_move);
    return alpha;
}

static int search_root(Board *b, int depth, Move *best_out) {
    TTEntry *e = &tt[b->hash & TT_MASK];
    uint16_t tt_move = (e->flag != 0 && e->key == b->hash) ? e->best_move : 0;

    Move moves[MAX_MOVES];
    int scores[MAX_MOVES];
    int count = generate_moves(b, moves, 0);
    for (int i = 0; i < count; i++) {
        scores[i] = (tt_move != 0 && pack_move(moves[i]) == tt_move)
                        ? 1000000
                        : score_move(b, moves[i]);
    }

    int found = 0;
    int alpha = -SEARCH_INF;
    uint16_t best_packed = 0;
    Undo u;

    for (int i = 0; i < count; i++) {
        pick_move(moves, scores, i, count);
        make_move(b, moves[i], &u);
        if (in_check(b, b->side ^ 1)) {
            unmake_move(b, moves[i], &u);
            continue;
        }

        int score = -negamax(b, depth - 1, -SEARCH_INF, -alpha, 1);
        unmake_move(b, moves[i], &u);

        if (!found || score > alpha) {
            alpha = score;
            *best_out = moves[i];
            best_packed = pack_move(moves[i]);
            found = 1;
        }
    }

    if (found) {
        tt_store(b->hash, score_to_tt(alpha, 0), depth, TT_EXACT, best_packed);
    }
    return found;
}

static int search_best_move(Board *b, int max_depth, Move *best_out) {
    if (max_depth < 1) max_depth = 1;
    int found = 0;
    for (int d = 1; d <= max_depth; d++) {
        if (!search_root(b, d, best_out)) {
            return 0;
        }
        found = 1;
    }
    return found;
}

#endif
