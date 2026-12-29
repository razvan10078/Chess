#include <stdio.h>
#include <string.h>
#include "board.h"
#include "search.h"

int main(void) {
    Board board;
    int has_pos = 0;
    char line[512];

    init_zobrist();

    while (fgets(line, sizeof(line), stdin) != NULL) {
        line[strcspn(line, "\r\n")] = '\0';

        if (strncmp(line, "position fen ", 13) == 0) {
            has_pos = parse_fen(&board, line + 13);
        } else if (strncmp(line, "go depth ", 9) == 0) {
            int depth = 1;
            if (!has_pos || sscanf(line + 9, "%d", &depth) != 1) {
                fprintf(stderr, "Bad go command or missing position: %s\n", line);
                continue;
            }
            if (depth < 1) depth = 1;

            Move best;
            if (search_best_move(&board, depth, &best)) {
                char uci[6];
                move_to_uci(best, uci);
                printf("bestmove %s\n", uci);
                fflush(stdout);
            } else {
                fprintf(stderr, "No legal moves available\n");
            }
        } else if (strcmp(line, "quit") == 0) {
            break;
        }
    }

    return 0;
}
