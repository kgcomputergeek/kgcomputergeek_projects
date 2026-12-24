'''
Day 84 - Tic Tac Toe
--------------------
This challenge is text-based Tic Tac Toe game meant to be played in the terminal.

sources:
https://webtigerpython.ethz.ch/

https://www.w3resource.com/projects/python/python-tic-tac-toe-game-project.php

https://python-online.ch/en/gamegrid/tictactoe/

https://www.cs.utexas.edu/~byoung/cs303e/project2-TicTacToe.html

How to play:
    python3 tic_tac_toe.py
Pick a mode (2 players, or vs. the computer on Easy or Hard), then take turns
typing a square number 1-9. Three in a row wins!
'''

import random

# ---------------------------------------------------------------------------
# THE BOARD
# The board is a plain list of 9 strings - one per square.
# A square is either "X", "O", or " " (a space means empty).
#
# Players pick squares 1-9 (like a phone keypad), but Python lists start
# counting at 0, so square 1 is board[0], square 5 is board[4], etc.
#
#    1 | 2 | 3          board[0] | board[1] | board[2]
#   ---+---+---
#    4 | 5 | 6    --->  board[3] | board[4] | board[5]
#   ---+---+---
#    7 | 8 | 9          board[6] | board[7] | board[8]
# ---------------------------------------------------------------------------

EMPTY = " " #defines a constant variable representing an unoccupied square on the board as a single blank space string


def new_board():
    """Return a fresh board: a list of 9 empty squares."""
    return [EMPTY] * 9


def print_board(board):
    """This prints out the current board, with the square numbers shown beside it
    so players always know which number picks which square."""
    print()
    for row in range(3):
        # This row's 3 squares, e.g. row 1 -> board[3], board[4], board[5]
        start = row * 3
        cells = board[start:start + 3]
        guide = [str(n) for n in range(start + 1, start + 4)]   # e.g. ["4", "5", "6"]

        print(f" {cells[0]} | {cells[1]} | {cells[2]}       {guide[0]} | {guide[1]} | {guide[2]}")
        if row < 2:   # no divider line under the last row
            print("---+---+---     ---+---+---")
    print()


def other_player(player):
    """Return the opponent's mark: "X" -> "O" and "O" -> "X"."""
    return "O" if player == "X" else "X"


def empty_squares(board):
    """Return the list positions (0-8) of every square that's still empty."""
    return [i for i, cell in enumerate(board) if cell == EMPTY]


# ---------------------------------------------------------------------------
# STEP 2 - PICKING A SQUARE
# input() always gives back text, so we check it carefully before using it:
#   - it must be a whole number   ("abc", "2.5", "" are rejected)
#   - it must be 1-9              ("0", "10" are rejected)
#   - that square must be empty
# .isdigit() is False for "-1", so negative numbers can't sneak in and pick
# board[-1] (Python's "last item") - the bug the w3resource version has.
# ---------------------------------------------------------------------------
def ask_human_move(board, player):
    """Keep asking until the player types a valid, empty square.
    Returns the board position (0-8)."""
    while True:
        answer = input(f"Player {player}, pick a square (1-9): ").strip()

        # Not a whole number ("abc", "2.5", "-1", blank) OR not 1-9 ("0", "10")
        if not answer.isdigit() or not 1 <= int(answer) <= 9:
            print("  Invalid input. Please type a number from 1-9.")
            continue

        square = int(answer)

        position = square - 1          # square 1 -> board[0]
        if board[position] != EMPTY:
            print(f"  Square {square} is already taken. Pick another one.")
            continue

        return position



# STEP 3 - WIN AND DRAW CHECKS
# There are only 8 ways to get three in a row, so we just list them all
# (as board positions 0-8) and check each one.

WIN_LINES = [
    (0, 1, 2), (3, 4, 5), (6, 7, 8),   # rows
    (0, 3, 6), (1, 4, 7), (2, 5, 8),   # columns
    (0, 4, 8), (2, 4, 6),              # diagonals
]


def get_winner(board):
    """Return "X" or "O" if that player has three in a row, otherwise None."""
    for a, b, c in WIN_LINES:
        if board[a] != EMPTY and board[a] == board[b] == board[c]:
            return board[a]
    return None


def is_full(board):
    """True when every square is taken. If nobody has won, that's a draw."""
    return EMPTY not in board



# ---STEP 5 - EASY COMPUTER: picks any empty square at random.--- #

def easy_computer_move(board, player):
    return random.choice(empty_squares(board))


# ----STEP 6 - HARD COMPUTER: the "minimax" algorithm.-----
"""

The computer imagines every possible way the rest of the game could go,
assuming BOTH players always make their best move, and scores each ending:
    computer wins -> positive    computer loses -> negative    draw -> 0
On its own turn it picks the highest score ("max"), and it assumes you'll
pick the move that's worst for it ("min") - hence the name "minimax".

Winning sooner scores higher (10 - depth), so it goes for the quickest win
and drags out a loss as long as possible.

Tic Tac Toe is small enough to check EVERY possible game, so the Hard
computer can never lose. The best you can do is a draw!

In order to "imagine" a move, we place the mark, score the board, then erase it
again (board[position] = EMPTY) so the real board is left unchanged.
"""

def minimax(board, player_to_move, computer, depth):
    """Score this board from the computer's point of view."""
    winner = get_winner(board)
    if winner == computer:
        return 10 - depth
    if winner is not None:
        return depth - 10
    if is_full(board):
        return 0

    scores = []
    for position in empty_squares(board):
        board[position] = player_to_move                  # try the move
        scores.append(minimax(board, other_player(player_to_move), computer, depth + 1))
        board[position] = EMPTY                           # undo it

    # Computer's turn -> take the best score. Human's turn -> assume the worst.
    if player_to_move == computer:
        return max(scores)
    return min(scores)


def hard_computer_move(board, player):
    """This function tries every empty square and pick the one minimax scores highest.
    If several moves score the same, it picks one of them at random so the
    computer doesn't play the exact same game every time."""
    best_score = None
    best_moves = []
    for position in empty_squares(board):
        board[position] = player                          # try the move
        score = minimax(board, other_player(player), player, 1)
        board[position] = EMPTY                           # undo it

        if best_score is None or score > best_score:
            best_score = score
            best_moves = [position]
        elif score == best_score:
            best_moves.append(position)
    return random.choice(best_moves)



# ---STEP 4 - THE GAME LOOP---

def ask_choice(prompt, options, hint):
    """Ask until the answer is one of the allowed options (e.g. "1", "2", "3").
    `hint` is what to tell the player if they type something else."""
    while True:
        answer = input(prompt).strip().lower()
        if answer in options:
            return answer
        print(f"  Invalid input. Please type {hint}.")


def ask_yes_no(prompt):
    """Ask a yes/no question. Returns True for yes, False for no."""
    answer = ask_choice(prompt, ["y", "n", "yes", "no"], "y or n")
    return answer.startswith("y")


# The 3 game modes
TWO_PLAYER = "2 players"
EASY = "Easy"
HARD = "Hard"


def choose_players():
    """Asks for the game mode. Returns (mode, players), where `players` is a
    dictionary saying who controls X and O: either "human" or a computer-move function."""
    print("How do you want to play?")
    print("  1) 2 players")
    print("  2) vs. computer (Easy)")
    print("  3) vs. computer (Hard - it can't lose!)")
    choice = ask_choice("Choose 1, 2, or 3: ", ["1", "2", "3"], "1, 2, or 3")

    if choice == "1":
        return TWO_PLAYER, {"X": "human", "O": "human"}

    if choice == "2":
        mode, computer = EASY, easy_computer_move
    else:
        mode, computer = HARD, hard_computer_move

    if ask_yes_no("Do you want to go first as X? (y/n): "):
        return mode, {"X": "human", "O": computer}
    return mode, {"X": computer, "O": "human"}


def announce_result(winner, mode, players):
    """Print a win/draw message that fits the mode being played."""
    if mode == TWO_PLAYER:
        if winner is None:
            print("It's a draw! Nobody wins this round.")
        else:
            print(f"Player {winner} wins! Congratulations!")
        return

    # vs. computer (Easy or Hard)
    if winner is None:
        if mode == HARD:
            print("It's a draw! That's the best anyone can do against Hard mode. Nice!")
        else:
            print("It's a draw!")
    elif players[winner] == "human":
        # Only possible on Easy - Hard mode can't lose.
        # The computer is a sore loser - this is its roast, from its point of view.
        print(f"You win as {winner}! Congratulations!")
        print("Computer: ...HUMANS SUCK!!")
    else:
        print(f"The computer ({winner}) wins! MACHINES RULE!! Better luck next time.")


def print_score(score, mode, players):
    """2 players: show X vs O. vs. computer: show You vs Computer."""
    if mode == TWO_PLAYER:
        print(f"Score -> Player X: {score['X']}   Player O: {score['O']}   Draws: {score['Draw']}")
    else:
        human = "X" if players["X"] == "human" else "O"
        computer = other_player(human)
        print(f"Score -> You ({human}): {score[human]}   "
              f"Computer ({computer}, {mode}): {score[computer]}   Draws: {score['Draw']}")


def play_round(players):
    """Play one full game. Returns "X", "O", or None for a draw."""
    board = new_board()
    player = "X"                       # X always goes first
    print_board(board)

    while True:
        if players[player] == "human":
            position = ask_human_move(board, player)
        else:
            position = players[player](board, player)
            print(f"Computer ({player}) picks square {position + 1}.")

        board[position] = player
        print_board(board)

        winner = get_winner(board)
        if winner:
            return winner
        if is_full(board):
            return None

        player = other_player(player)


def main():
    print("=" * 30)
    print("   Welcome to Tic Tac Toe!")
    print("=" * 30)

    mode, players = choose_players()
    score = {"X": 0, "O": 0, "Draw": 0}

    while True:
        winner = play_round(players)

        announce_result(winner, mode, players)
        score[winner or "Draw"] += 1           # None (a draw) -> "Draw"
        print_score(score, mode, players)

        if not ask_yes_no("Play again? (y/n): "):
            print("Thanks for playing!")
            break


if __name__ == "__main__":
    try:
        main()
    except (KeyboardInterrupt, EOFError):
        # please use Ctrl+C (or closing the input) quits cleanly instead of showing an error.
        print("\nThanks for playing!")
