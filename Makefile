CC     := gcc
CFLAGS := -O3 -Wall -Wextra -std=c11

ifeq ($(OS),Windows_NT)
EXE    := .exe
PYTHON := $(if $(wildcard .venv/Scripts/python.exe),.venv/Scripts/python.exe,python)
else
EXE    :=
PYTHON := $(if $(wildcard .venv/bin/python),.venv/bin/python,python3)
endif

BOT_DIR     := bot-files
BOT_SRC     := $(BOT_DIR)/main.c
BOT_HEADERS := $(addprefix $(BOT_DIR)/, board.h movegen.h eval.h search.h)
BOT_BIN     := bot$(EXE)

PY_ENTRY  := main.py
GAME_NAME := chess
GAME_BIN  := $(GAME_NAME)$(EXE)

.PHONY: all game run clean

all: $(BOT_BIN) game

ifneq ($(EXE),)
.PHONY: bot
bot: $(BOT_BIN)
endif

$(BOT_BIN): $(BOT_SRC) $(BOT_HEADERS)
	$(CC) $(CFLAGS) $(BOT_SRC) -o $(BOT_BIN)

game: $(GAME_BIN)

$(GAME_BIN): $(PY_ENTRY)
	$(PYTHON) -m PyInstaller --onefile --name $(GAME_NAME) --distpath . $(PY_ENTRY)

run: all
	./$(GAME_BIN)

clean:
	rm -rf $(BOT_BIN) $(GAME_BIN) build $(GAME_NAME).spec __pycache__