"""
Assignment II - Starter Code: Connect 4 in Pygame with MCTS based hint for 2 human players.

This file is meant to be the starter code, it is not a requirement, feel free to ignore it.
In your tasks, you need to implement:
    -  1 human player against an AI agent
    -  2 AI agents playing against each other.

Run this sample codeussing: 
    python connect4_mcts.py

Rememever that you need Pygame installed:
    pip install pygame
"""

import pygame
import sys
import math
import random

# ==========================================
#              PART 1 - GAME CONSTANTS AND COLORS
#             ==========================

# In Connect 4, the board has 6 rows and 7 columns.
ROWS = 6
COLS = 7

# Game modes
MODE_HUMAN_VS_HUMAN = 1
MODE_HUMAN_VS_AI = 2
MODE_AI_VS_AI = 3

# So I use simple integers to represent the content of each cell.
EMPTY = 0      # No piece in this cell
PLAYER1 = 1    # Player 1 piece (red)
PLAYER2 = 2    # Player 2 piece (yellow)

# Visual settings for Pygame. Up to you if you want to tweak these to resiz
SQUARESIZE = 100
RADIUS = SQUARESIZE // 2 - 5

# Enhanced Colors with modern design (RGB format)
BOARD_COLOR = (25, 60, 130)          # Deep blue board
BOARD_BORDER = (15, 40, 90)          # Darker blue border
BG_COLOR = (20, 20, 35)              # Dark navy background
PLAYER1_COLOR = (220, 50, 50)        # Vibrant red
PLAYER1_GLOW = (255, 100, 100)       # Red glow effect
PLAYER2_COLOR = (255, 215, 0)        # Gold yellow
PLAYER2_GLOW = (255, 255, 100)       # Yellow glow effect
TEXT_COLOR = (255, 255, 255)         # White text
SUBTITLE_COLOR = (180, 180, 220)     # Light purple for subtitles
HINT_COLOR = (0, 255, 150)           # Bright green hint
WINNING_COLOR = (0, 255, 255)        # Cyan for winning line
MENU_HIGHLIGHT = (100, 200, 255)     # Light blue highlight
STATS_COLOR = (150, 150, 200)        # Purple-ish for stats

# AI Difficulty Levels
AI_DIFFICULTY = {
    'easy': 100,      # 100 MCTS iterations
    'medium': 400,    # 400 MCTS iterations
    'hard': 800,      # 800 MCTS iterations
    'expert': 1500    # 1500 MCTS iterations
}
DEFAULT_DIFFICULTY = 'medium'

# Screen size - Split screen layout
GAME_WIDTH = COLS * SQUARESIZE  # Left side for game board
ANALYTICS_WIDTH = 400  # Right side for analytics panel
WIDTH = GAME_WIDTH + ANALYTICS_WIDTH
# Extra 2 rows of space for messages and hint marker
HEIGHT = (ROWS + 2) * SQUARESIZE
SIZE = (WIDTH, HEIGHT)

FPS = 60


# ====================================
#              PART 2 - GAME STATISTICS AND STATE
# ====================================

class GameStats:
    """
    Track game statistics for analytics and display.
    """

    def __init__(self):
        self.moves_played = 0
        self.ai_thinking_times = []
        self.player1_wins = 0
        self.player2_wins = 0
        self.draws = 0
        self.current_game_moves = []
        self.last_move_time = 0

    def record_move(self, column, player, thinking_time=0):
        self.moves_played += 1
        self.current_game_moves.append((column, player))
        if thinking_time > 0:
            self.ai_thinking_times.append(thinking_time)
            self.last_move_time = thinking_time

    def record_game_end(self, winner):
        if winner == PLAYER1:
            self.player1_wins += 1
        elif winner == PLAYER2:
            self.player2_wins += 1
        else:
            self.draws += 1
        self.current_game_moves = []

    def reset_game(self):
        self.current_game_moves = []
        self.last_move_time = 0

    def get_avg_thinking_time(self):
        if not self.ai_thinking_times:
            return 0
        return sum(self.ai_thinking_times) / len(self.ai_thinking_times)


class Connect4State:
    """
    This class represents a Connect 4 game state.

    It contains:
    - The board, a list of lists of integers.
    - The current player who should move next.

    I will keep all the game logic here, but again this is not a requirement so feel free:
    - Getting legal moves
    - Applying a move
    - Checking for a win or a draw
    """

    def __init__(self, board=None, current_player=PLAYER1):
        """
        Constructor for the game state.

        board:
            Either None (start a new empty baord)
            or an existing 2D list to copy.

        current_player:
            Either PLAYER1 or PLAYER2.
        """
        if board is None:
            # Create an empty baord with ROWS x COLS filled with EMPTY
            self.board = [[EMPTY for _ in range(COLS)] for _ in range(ROWS)]
        else:
            # Make a deep copy of the baord so we do not modify the original
            self.board = [row[:] for row in board]

        self.current_player = current_player

    def clone(self):
        """
        Create a new Connect4State with the same board and current player.

        Useful in MCTS when we want to simulate moves without
        changing the original game state.
        """
        return Connect4State(self.board, self.current_player)

    def get_legal_moves(self):
        """
        Return a lits of columns (indices from 0 to COLS - 1)
        where a piece can still be dropped.

        A column is legal if its top cell (row 0) is EMPTY !!!! This is very important in the game logic
        """
        moves = []
        for c in range(COLS):
            if self.board[0][c] == EMPTY:
                moves.append(c)
        return moves

    def make_move(self, col):
        """
        Drop a piece for the current player in the given column.

        If the column is valid:
            - The piece will fall to the lowest available row.
            - The current player will switch to the other player.
            - The function returns True.

        If the column is full:
            - The function retunrs False and does nothing.
        """
        for r in range(ROWS - 1, -1, -1):  # Start from bottom row and go up
            if self.board[r][col] == EMPTY:
                self.board[r][col] = self.current_player
                # Switch to the other player
                self.current_player = PLAYER1 if self.current_player == PLAYER2 else PLAYER2
                return True
        return False  # Column was full

    def check_winner(self):
        """
        Check if there is a winner on the baord.

        Right, we need to look for 4 equal, non empty pieces in:
        - Horizontal lines
        - Vertical lines
        - Diagonals from top left to bottom right
        - Diagonals from bottom left to top right\
        This is very important.

        Returns:
            PLAYER1 if player 1 wins
            PLAYER2 if player 2 wins
            None if there is no winner
        """

        # Horizontal check
        for r in range(ROWS):
            for c in range(COLS - 3):
                piece = self.board[r][c]
                if piece != EMPTY:
                    if all(self.board[r][c + i] == piece for i in range(4)):
                        return piece

        # Vertical check
        for c in range(COLS):
            for r in range(ROWS - 3):
                piece = self.board[r][c]
                if piece != EMPTY:
                    if all(self.board[r + i][c] == piece for i in range(4)):
                        return piece

        # Diagonal check (top left to bottom right)
        for r in range(ROWS - 3):
            for c in range(COLS - 3):
                piece = self.board[r][c]
                if piece != EMPTY:
                    if all(self.board[r + i][c + i] == piece for i in range(4)):
                        return piece

        # Diagonal check (bottom left to top right)
        for r in range(3, ROWS):
            for c in range(COLS - 3):
                piece = self.board[r][c]
                if piece != EMPTY:
                    if all(self.board[r - i][c + i] == piece for i in range(4)):
                        return piece

        # No winner found
        return None

    def is_full(self):
        """
        Check if the board is full.

        If the top row has no EMPTY cells, then no more moves can be played.
        """
        return all(self.board[0][c] != EMPTY for c in range(COLS))

    def is_terminal(self):
        """
        Check if the game is over.

        The game is terminal if:
        - someone won, or
        - the board is full (draw).
        """
        if self.check_winner() is not None:
            return True
        if self.is_full():
            return True
        return False

    def get_winning_positions(self):
        """
        Get the positions (row, col) of the winning four pieces.
        Returns list of tuples or None if no winner.
        """
        # Horizontal check
        for r in range(ROWS):
            for c in range(COLS - 3):
                piece = self.board[r][c]
                if piece != EMPTY:
                    if all(self.board[r][c + i] == piece for i in range(4)):
                        return [(r, c + i) for i in range(4)]

        # Vertical check
        for c in range(COLS):
            for r in range(ROWS - 3):
                piece = self.board[r][c]
                if piece != EMPTY:
                    if all(self.board[r + i][c] == piece for i in range(4)):
                        return [(r + i, c) for i in range(4)]

        # Diagonal check (top left to bottom right)
        for r in range(ROWS - 3):
            for c in range(COLS - 3):
                piece = self.board[r][c]
                if piece != EMPTY:
                    if all(self.board[r + i][c + i] == piece for i in range(4)):
                        return [(r + i, c + i) for i in range(4)]

        # Diagonal check (bottom left to top right)
        for r in range(3, ROWS):
            for c in range(COLS - 3):
                piece = self.board[r][c]
                if piece != EMPTY:
                    if all(self.board[r - i][c + i] == piece for i in range(4)):
                        return [(r - i, c + i) for i in range(4)]

        return None


# ============================================================
#                 PART 3 - MCTS EXPLANATION
# ============================================================

"""
Let me now explain the Monte Carlo Tree Search (MCTS) algorithm that we will use
to suggest a good move as a hint for the current player.

MCTS is built on 4 main steps that are repeated many times:

1. SELECTION
   - Start from the root node that represents the current game state.
   - If the node has already been visited and fully expanded,
     we use a formula called UCT (Upper Confidence bound applied to Trees)
     to pick the child that balances:
        * Exploitation: children that won more often in the past.
        * Exploration: children that have been visited fewer times.
   - We follow this path of best children until we reach a node that:
        * is not fully expanded, or
        * represents a terminal game state (win, loss, or draw).

2. EXPANSION
   - If the selected node is not terminal, we can add a new child.
   - A child corresponds to playing one of the moves that has not been tried yet.
   - We pick one untried move, apply it to a copy of the game state,
     and create a new child node that stores this new state.

3. SIMULATION (also called ROLLOUT)
   - From the newly created child state, we play a random game until the end.
   - That means we randomly select legal moves until we reach a win, loss, or draw.
   - At the end we know the result:
        * The root player wins, loses, or it is a draw.
   - We convert this result into a numeric reward:
        * 1.0 for a win for the root player
        * 0.0 for a loss for the root player
        * 0.5 for a draw

4. BACKPROPAGATION
   - We then walk back from the simulation node up to the root node.
   - For each node on this path we:
        * Increase the visit count.
        * Add the reward to the node's total wins.
   - This way, each node stores:
        * How many times we visited it.
        * How many wins the root player got through this node.

After doing many iterations of these four steps:
   - The root node will have some children, each corresponding to a possible move.
   - Each child has a visit count and a total win count.
   - We can then pick the child that has the most visits.
   - The move that leads to that child is our suggested move.

The main idea:
   - Random simulations plus statistics guide us to good moves.
   - More iterations usually gives a smarter suggestion.
"""


# ============================================================
#              PART 4 - MCTS DATA STRUCTURES AND CODE
# ============================================================

class MCTSNode:
    """
    Node in the MCTS tree.

    It stores:
    - state: a Connect4State instance
    - parent: parent node in the tree (None for root)
    - move: the move (column index) that led from the parent state to this state
    - children: list of child MCTSNode objects
    - visits: how many times this node was visited in the search
    - wins: total reward from the root player's perspective
    """

    def __init__(self, state, parent=None, move=None):
        self.state = state          # Game state at this node
        self.parent = parent        # Parent node
        self.move = move            # Move that led to this node from parent
        self.children = []          # List of child MCTSNode instances
        self.visits = 0             # Number of times this node has been visited
        self.wins = 0.0             # Sum of rewards from root player's point of view

    def is_fully_expanded(self):
        """
        Check if this node has created children for all legal moves.

        If the state is terminal, we consider it fully expanded,
        because there are no moves to expand.

        Otherwise:
        - We get all legal moves from this state.
        - We compare them with the moves that are already used by children.
        - If every legal move has a child, then the node is fully expanded.
        """
        if self.state.is_terminal():
            return True

        child_moves = {child.move for child in self.children}
        legal_moves = set(self.state.get_legal_moves())
        # Node is fully expanded if:
        # - the number of children matches the number of legal moves
        # - and every legal move already has a child
        return legal_moves.issubset(child_moves) and len(legal_moves) == len(child_moves)

    def best_child(self, c_param=1.4):
        """
        Select a child using the UCT formula.

        UCT score for a child:
            exploit = wins / visits
            explore = sqrt( 2 * ln(parent_visits) / child_visits )
            score = exploit + c_param * explore

        - exploit encourages moves that have good win ratio.
        - explore encourages trying moves that are less visited.

        c_param (exploration constant) controls how much we explore.
        A common choice is around 1.4 (square root of 2).

        If a child has never been visited (visits == 0),
        we treat its score as infinity to ensure it is explored at least once.
        """
        best_score = float("-inf")
        best_children = []

        for child in self.children:
            if child.visits == 0:
                # Encourage at least one visit for every child
                score = float("inf")
            else:
                exploit = child.wins / child.visits
                explore = math.sqrt(2 * math.log(self.visits) / child.visits)
                score = exploit + c_param * explore

            # Keep track of the best score and all children that achieve it
            if score > best_score:
                best_score = score
                best_children = [child]
            elif score == best_score:
                best_children.append(child)

        # If several children tie, pick one at random
        return random.choice(best_children)

    def most_visited_child(self):
        """
        After MCTS finishes, we want to pick the move that was explored the most.

        This function returns the child with the highest visit count.
        If there are no children (no moves), returns None.
        """
        if not self.children:
            return None
        return max(self.children, key=lambda c: c.visits)

    def get_ucb_score(self, c_param=1.4):
        """
        Calculate the UCB score for this node.
        Used for analytics display.
        """
        if self.visits == 0 or self.parent is None:
            return 0.0
        exploit = self.wins / self.visits
        explore = math.sqrt(2 * math.log(self.parent.visits) / self.visits)
        return exploit + c_param * explore

    def get_win_rate(self):
        """
        Calculate the win rate for this node.
        """
        if self.visits == 0:
            return 0.0
        return self.wins / self.visits


class MCTSAnalytics:
    """
    Store detailed MCTS analytics for display.
    """

    def __init__(self):
        self.column_visits = {}      # visits per column (0-6)
        self.column_wins = {}        # wins per column
        self.column_win_rates = {}   # win rate per column
        self.column_ucb_scores = {}  # UCB score per column
        self.best_move = None        # the selected move
        self.total_iterations = 0    # total MCTS iterations
        self.root_visits = 0         # root node visits

    def calculate_from_root(self, root_node):
        """
        Extract analytics from the root node's children.
        """
        self.root_visits = root_node.visits

        for child in root_node.children:
            col = child.move
            self.column_visits[col] = child.visits
            self.column_wins[col] = child.wins
            self.column_win_rates[col] = child.get_win_rate()
            self.column_ucb_scores[col] = child.get_ucb_score()

        # Fill in unvisited columns with zeros
        for col in range(COLS):
            if col not in self.column_visits:
                self.column_visits[col] = 0
                self.column_wins[col] = 0.0
                self.column_win_rates[col] = 0.0
                self.column_ucb_scores[col] = 0.0


def rollout(state, root_player):
    """
    Perform a random simulation (rollout) from the given state until the game ends.

    We work on a cloned state so we do not modify the original.

    At each step:
        - Get the list of legal moves.
        - Pick one move uniformly at random.
        - Apply this move.

    When the game reaches a terminal state:
        - If the winner is the root player, we return 1.0
        - If the winner is the opponent, we return 0.0
        - If there is no winner (draw), we return 0.5

    Arguments:
        state: Connect4State from which to start simulation
        root_player: the player we consider as "our" perspective
    """
    temp_state = state.clone()

    # Play random moves until the game is over
    while not temp_state.is_terminal():
        legal_moves = temp_state.get_legal_moves()
        if not legal_moves:
            break  # No moves left, should be a draw
        move = random.choice(legal_moves)
        temp_state.make_move(move)

    # Game is over, check the result
    winner = temp_state.check_winner()
    if winner is None:
        return 0.5
    if winner == root_player:
        return 1.0
    else:
        return 0.0


def mcts_search(root_state, n_iter=400, reuse_tree=None):
    """
    Run MCTS from the given root_state and return the best move.

    Arguments:
        root_state:
            The current game state from which we search.
        n_iter:
            Number of MCTS iterations. More iterations usually means a better hint
            but it is also slower.
        reuse_tree:
            Optional MCTSNode to reuse from previous search. Enables tree reuse
            for stable visit counts and AlphaZero-style behavior.

    Returns:
        A tuple of (best_move, analytics, root_node) where:
        - best_move: the column index of the suggested move
        - analytics: MCTSAnalytics object with search statistics
        - root_node: the root node for potential reuse in next search

    Steps:
        1. Create or reuse a root MCTSNode.
        2. For n_iter iterations:
            a) Selection
            b) Expansion
            c) Simulation
            d) Backpropagation
        3. Return the move of the most visited child of the root.
    """
    # If the game is already finished, we return no move
    if root_state.is_terminal():
        return None, MCTSAnalytics(), None

    # The root player is the player who is about to move in root_state
    root_player = root_state.current_player

    # Reuse tree if provided, otherwise create new root node
    if reuse_tree is not None:
        root_node = reuse_tree
        # Update the state to match current position
        root_node.state = root_state.clone()
    else:
        # Create a root node for the MCTS tree
        root_node = MCTSNode(root_state.clone())

    for _ in range(n_iter):
        # 1. Start at the root node and work on a fresh copy of root_state
        node = root_node
        state = root_state.clone()

        # 2. SELECTION
        # While the current node has children, is fully expanded,
        # and the state is not terminal, choose the best child with UCT.
        while node.children and node.is_fully_expanded() and not state.is_terminal():
            node = node.best_child()
            # Apply the move that led to this child to our simulation state
            if node.move is not None:
                state.make_move(node.move)

        # 3. EXPANSION
        # If the state is not terminal, we can expand by creating a new child.
        if not state.is_terminal():
            legal_moves = state.get_legal_moves()
            existing_moves = {child.move for child in node.children}
            # Untried moves are legal moves without a child yet
            untried_moves = [m for m in legal_moves if m not in existing_moves]

            if untried_moves:
                # Pick one untried move at random
                move = random.choice(untried_moves)
                # Apply it to the simulation state
                state.make_move(move)
                # Create the new child node
                child_node = MCTSNode(state.clone(), parent=node, move=move)
                # Attach this new child to the tree
                node.children.append(child_node)
                # And select this new child as the node to simulate from
                node = child_node

        # 4. SIMULATION (ROLLOUT)
        # From this node's state, simulate a random game until the end.
        reward = rollout(state, root_player)

        # 5. BACKPROPAGATION
        # Walk up the tree and update visit and win counts.
        while node is not None:
            node.visits += 1
            node.wins += reward
            node = node.parent

    # After finishing all iterations, pick the child with the most visits.
    best_child = root_node.most_visited_child()

    # Create analytics object
    analytics = MCTSAnalytics()
    analytics.total_iterations = n_iter
    analytics.calculate_from_root(root_node)

    if best_child is None:
        return None, analytics, None

    analytics.best_move = best_child.move
    return best_child.move, analytics, root_node


# ============================================================
#             PART 5 - MCTS ANALYTICS DISPLAY (RIGHT PANEL)
# ============================================================

def draw_mcts_analytics(screen, analytics, font, game_mode=None, current_player=None):
    """
    Draw detailed MCTS analytics in the right panel.

    Displays:
    - Win rate for each column
    - UCB score for each column
    - Number of visits per column
    - Winning rate percentage
    - Visual bar charts
    """
    # Always draw the panel background even if no analytics yet
    # if analytics is None:
    #     return

    # Right panel starts after game board
    panel_x = GAME_WIDTH + 10
    panel_width = ANALYTICS_WIDTH - 20

    # Draw panel background
    pygame.draw.rect(screen, (30, 30, 50),
                     (GAME_WIDTH, 0, ANALYTICS_WIDTH, HEIGHT))
    pygame.draw.line(screen, MENU_HIGHLIGHT, (GAME_WIDTH, 0),
                     (GAME_WIDTH, HEIGHT), 3)

    title_font = pygame.font.SysFont("poppins", 24, bold=True)
    header_font = pygame.font.SysFont("poppins", 18, bold=True)
    normal_font = pygame.font.SysFont("poppins", 16)
    small_font = pygame.font.SysFont("poppins", 14)

    y = 20

    # Title
    title = title_font.render("MCTS ANALYSIS", True, MENU_HIGHLIGHT)
    screen.blit(title, (panel_x + 80, y))
    y += 35

    # Status indicator with iteration count
    status_text = "AI Decision Analysis"
    if game_mode == MODE_HUMAN_VS_HUMAN:
        player_name = f"Player {current_player}" if current_player else "Current Player"
        status_text = f"{player_name} Hint"
    elif game_mode == MODE_HUMAN_VS_AI:
        status_text = "AI Opponent Analysis"

    # Add iteration info if analytics available
    if analytics and analytics.total_iterations > 0:
        status_text += f" ({analytics.total_iterations} iter)"

    status = small_font.render(status_text, True, SUBTITLE_COLOR)
    status_rect = status.get_rect(center=(panel_x + 150, y))
    screen.blit(status, status_rect)
    y += 25

    pygame.draw.line(screen, STATS_COLOR, (panel_x, y),
                     (panel_x + panel_width, y), 1)
    y += 15

    # Selected Move Box
    if analytics is not None and analytics.best_move is not None:
        box_rect = pygame.Rect(panel_x, y, panel_width, 50)
        pygame.draw.rect(screen, (20, 60, 40), box_rect)
        pygame.draw.rect(screen, HINT_COLOR, box_rect, 2)

        selected_label = normal_font.render(
            "SELECTED COLUMN:", True, TEXT_COLOR)
        screen.blit(selected_label, (panel_x + 10, y + 8))

        col_num = header_font.render(
            str(analytics.best_move), True, HINT_COLOR)
        screen.blit(col_num, (panel_x + panel_width - 40, y + 5))

        # Win rate and visits
        win_rate = analytics.column_win_rates.get(analytics.best_move, 0.0)
        visits = analytics.column_visits.get(analytics.best_move, 0)
        info_text = small_font.render(
            f"Win Rate: {win_rate*100:.1f}% | Visits: {visits}", True, SUBTITLE_COLOR)
        screen.blit(info_text, (panel_x + 10, y + 30))
    else:
        # Show placeholder when no analytics yet
        box_rect = pygame.Rect(panel_x, y, panel_width, 50)
        pygame.draw.rect(screen, (40, 40, 60), box_rect)
        pygame.draw.rect(screen, STATS_COLOR, box_rect, 2)

        # placeholder_text = normal_font.render(
        #     "Waiting for move...", True, SUBTITLE_COLOR)
        # placeholder_rect = placeholder_text.get_rect(
        #     center=(panel_x + panel_width // 2, y + 25))
        # screen.blit(placeholder_text, placeholder_rect)

    y += 60

    # Column Details Header
    header = header_font.render("Column Analysis (0-6)", True, TEXT_COLOR)
    screen.blit(header, (panel_x, y))
    y += 25

    # Draw each column's stats
    for col in range(COLS):
        visits = analytics.column_visits.get(col, 0) if analytics else 0
        win_rate = analytics.column_win_rates.get(
            col, 0.0) if analytics else 0.0
        ucb = analytics.column_ucb_scores.get(col, 0.0) if analytics else 0.0

        is_best = (analytics and col == analytics.best_move)
        text_color = HINT_COLOR if is_best else TEXT_COLOR

        # Column number and label for best move
        col_text = f"Col {col}:"
        col_label = normal_font.render(col_text, True, text_color)
        screen.blit(col_label, (panel_x, y))

        # Visits
        visits_text = small_font.render(f"Visits: {visits}", True, text_color)
        screen.blit(visits_text, (panel_x + 70, y))

        y += 18

        # Win rate bar
        bar_width = int((panel_width - 100) * win_rate)
        bar_rect = pygame.Rect(panel_x + 20, y, bar_width, 12)
        pygame.draw.rect(
            screen, HINT_COLOR if is_best else PLAYER1_COLOR, bar_rect)
        pygame.draw.rect(screen, TEXT_COLOR, (panel_x +
                         20, y, panel_width - 100, 12), 1)

        win_text = small_font.render(
            f"Win: {win_rate*100:.1f}%", True, text_color)
        screen.blit(win_text, (panel_x + panel_width - 75, y))

        y += 20

        # UCB score
        ucb_text = small_font.render(f"UCB: {ucb:.3f}", True, text_color)
        screen.blit(ucb_text, (panel_x + 20, y))

        y += 20

        # Separator
        if col < COLS - 1:
            pygame.draw.line(screen, (50, 50, 70), (panel_x, y),
                             (panel_x + panel_width, y), 1)
            y += 5

    # Summary at bottom
    y = HEIGHT - 150
    pygame.draw.line(screen, STATS_COLOR, (panel_x, y),
                     (panel_x + panel_width, y), 2)
    y += 10

    summary_label = header_font.render("Summary", True, MENU_HIGHLIGHT)
    screen.blit(summary_label, (panel_x, y))
    y += 25

    total_visits = sum(analytics.column_visits.values()) if analytics else 0
    total_iterations = analytics.total_iterations if analytics else 0
    iterations_text = small_font.render(
        f"Total Iterations: {total_iterations}", True, SUBTITLE_COLOR)
    screen.blit(iterations_text, (panel_x, y))
    y += 18

    total_text = small_font.render(
        f"Total Visits: {total_visits}", True, SUBTITLE_COLOR)
    screen.blit(total_text, (panel_x, y))
    y += 18

    if analytics and analytics.best_move is not None:
        best_ucb = analytics.column_ucb_scores.get(analytics.best_move, 0.0)
        best_text = small_font.render(
            f"Best UCB Score: {best_ucb:.3f}", True, HINT_COLOR)
        screen.blit(best_text, (panel_x, y))
        y += 20

        # AI Confidence Meter - based on visit distribution
        best_visits = analytics.column_visits.get(analytics.best_move, 0)
        confidence = (best_visits / total_visits *
                      100) if total_visits > 0 else 0
        confidence_label = small_font.render(
            "AI Confidence:", True, SUBTITLE_COLOR)
        screen.blit(confidence_label, (panel_x, y))

        # Confidence bar with gradient effect
        bar_y = y + 15
        bar_height = 12
        confidence_width = int((panel_width - 10) * (confidence / 100))

        # Color gradient based on confidence level
        if confidence >= 70:
            bar_color = HINT_COLOR  # High confidence - green
        elif confidence >= 50:
            bar_color = PLAYER2_COLOR  # Medium confidence - yellow
        else:
            bar_color = PLAYER1_COLOR  # Low confidence - red

        pygame.draw.rect(screen, (40, 40, 60),
                         (panel_x, bar_y, panel_width - 60, bar_height))
        pygame.draw.rect(screen, bar_color, (panel_x, bar_y,
                         confidence_width, bar_height))
        pygame.draw.rect(screen, TEXT_COLOR, (panel_x, bar_y,
                         panel_width - 60, bar_height), 1)

        confidence_text = small_font.render(
            f"{confidence:.1f}%", True, TEXT_COLOR)
        screen.blit(confidence_text, (panel_x + panel_width - 50, bar_y))
# ============================================================
#             PART 6 - ENHANCED DRAWING WITH ANIMATIONS
# ============================================================


def draw_board(screen, state, font, hint_col=None, message="", stats=None, winning_positions=None, animation_frame=0, mcts_analytics=None, game_mode=None, current_player=None):
    """
    Enhanced drawing with visual effects.

    This includes:
    - Gradient background
    - Message text at the top with styling
    - Animated hint marker with pulsing effect
    - Board with border effects
    - Pieces with glow effects
    - Winning line highlighting with animation
    - Statistics display

    Arguments:
        screen: the Pygame surface where we draw
        state: the Connect4State we want to display
        font: a Pygame font object for rendering text
        hint_col: optional column index for the hint move
        message: text message to display at the top
        stats: GameStats object for statistics display
        winning_positions: list of (row, col) tuples for winning pieces
        animation_frame: frame counter for animations
    """
    # Fill the screen with background color
    screen.fill(BG_COLOR)

    # Draw message area at the top with shadow effect
    shadow_surface = font.render(message, True, (0, 0, 0))
    screen.blit(shadow_surface, (12, 7))
    text_surface = font.render(message, True, TEXT_COLOR)
    screen.blit(text_surface, (10, 5))

    # Draw statistics if available
    if stats:
        small_font = pygame.font.SysFont("arial", 18)
        stats_text = f"Moves: {len(stats.current_game_moves)}"
        if stats.last_move_time > 0:
            stats_text += f" | AI Time: {stats.last_move_time:.2f}s"
        stats_surface = small_font.render(stats_text, True, STATS_COLOR)
        screen.blit(stats_surface, (10, 35))

        # Session stats in top right
        if stats.player1_wins + stats.player2_wins + stats.draws > 0:
            session = f"P1:{stats.player1_wins} P2:{stats.player2_wins} Draw:{stats.draws}"
            session_surface = small_font.render(session, True, STATS_COLOR)
            screen.blit(session_surface, (WIDTH - 220, 35))

    # Draw animated hint marker with pulsing effect (on game board)
    if hint_col is not None:
        x_center = hint_col * SQUARESIZE + SQUARESIZE // 2
        pulse = abs(math.sin(animation_frame * 0.1)) * 10 + RADIUS // 2
        # Outer glow
        for i in range(3, 0, -1):
            alpha_color = (0, 200 - i * 30, 100 - i * 20)
            pygame.draw.circle(
                screen,
                alpha_color,
                (x_center, SQUARESIZE),
                int(pulse + i * 3),
            )
        # Main hint
        pygame.draw.circle(
            screen,
            HINT_COLOR,
            (x_center, SQUARESIZE),
            int(pulse),
        )
        # Draw arrow indicator
        arrow_points = [
            (x_center, SQUARESIZE + 30),
            (x_center - 10, SQUARESIZE + 15),
            (x_center + 10, SQUARESIZE + 15)
        ]
        pygame.draw.polygon(screen, HINT_COLOR, arrow_points)

    # Draw board with border effects (left side only)
    for c in range(COLS):
        for r in range(ROWS):
            # Draw board cell with border
            pygame.draw.rect(
                screen,
                BOARD_BORDER,
                (
                    c * SQUARESIZE,
                    (r + 2) * SQUARESIZE,
                    SQUARESIZE,
                    SQUARESIZE,
                ),
                3  # Border width
            )
            pygame.draw.rect(
                screen,
                BOARD_COLOR,
                (
                    c * SQUARESIZE + 2,
                    (r + 2) * SQUARESIZE + 2,
                    SQUARESIZE - 4,
                    SQUARESIZE - 4,
                ),
            )
            # Draw hole
            pygame.draw.circle(
                screen,
                BG_COLOR,
                (
                    c * SQUARESIZE + SQUARESIZE // 2,
                    (r + 2) * SQUARESIZE + SQUARESIZE // 2,
                ),
                RADIUS,
            )

    # Draw pieces with glow effects
    for c in range(COLS):
        for r in range(ROWS):
            piece = state.board[r][c]
            if piece == EMPTY:
                continue

            center_x = c * SQUARESIZE + SQUARESIZE // 2
            center_y = (r + 2) * SQUARESIZE + SQUARESIZE // 2

            # Determine colors
            if piece == PLAYER1:
                main_color = PLAYER1_COLOR
                glow_color = PLAYER1_GLOW
            else:
                main_color = PLAYER2_COLOR
                glow_color = PLAYER2_GLOW

            # Check if this is a winning piece
            is_winning = winning_positions and (r, c) in winning_positions

            if not is_winning:
                # Normal glow effect (only for non-winning pieces)
                pygame.draw.circle(
                    screen,
                    glow_color,
                    (center_x, center_y),
                    RADIUS + 3,
                )

            # Draw main piece
            pygame.draw.circle(
                screen,
                main_color,
                (center_x, center_y),
                RADIUS,
            )

            # Add shine effect
            shine_offset = RADIUS // 3
            pygame.draw.circle(
                screen,
                (255, 255, 255, 128) if piece == PLAYER1 else (255, 255, 200, 128),
                (center_x - shine_offset, center_y - shine_offset),
                RADIUS // 4,
            )

    # Draw winning line if exists
    if winning_positions and len(winning_positions) == 4:
        # Animated line connecting winning pieces
        line_width = int(5 + abs(math.sin(animation_frame * 0.15)) * 3)
        start_pos = winning_positions[0]
        end_pos = winning_positions[3]
        start_x = start_pos[1] * SQUARESIZE + SQUARESIZE // 2
        start_y = (start_pos[0] + 2) * SQUARESIZE + SQUARESIZE // 2
        end_x = end_pos[1] * SQUARESIZE + SQUARESIZE // 2
        end_y = (end_pos[0] + 2) * SQUARESIZE + SQUARESIZE // 2
        pygame.draw.line(screen, WINNING_COLOR,
                         (start_x, start_y), (end_x, end_y), line_width)
        pygame.draw.line(screen, (255, 255, 255),
                         (start_x, start_y), (end_x, end_y), line_width - 2)

    # Draw MCTS analytics in right panel (always show panel)
    draw_mcts_analytics(screen, mcts_analytics, font,
                        game_mode, current_player)

    # Finally, update the display
    pygame.display.update()


# ============================================================
#              PART 6 - ENHANCED GAME MODE SELECTION MENU
# ============================================================

def draw_menu(screen, font, selected_difficulty='medium'):
    """
    Draw enhanced game mode selection menu with difficulty option.
    """
    screen.fill(BG_COLOR)

    title_font = pygame.font.SysFont("arial", 42, bold=True)
    subtitle_font = pygame.font.SysFont("arial", 20)
    option_font = pygame.font.SysFont("arial", 28)
    small_font = pygame.font.SysFont("arial", 18)

    # Title with shadow

    title = title_font.render("CarloConnect", True, PLAYER2_COLOR)
    title_rect = title.get_rect(center=(WIDTH // 2, 40))
    screen.blit(title, title_rect)

    # Subtitle
    subtitle = subtitle_font.render(
        "Monte Carlo Tree Search AI", True, SUBTITLE_COLOR)
    sub_rect = subtitle.get_rect(center=(WIDTH // 2, 85))
    screen.blit(subtitle, sub_rect)

    # Draw decorative line
    pygame.draw.line(screen, MENU_HIGHLIGHT, (WIDTH // 2 -
                     150, 110), (WIDTH // 2 + 150, 110), 2)

    # Instructions
    instructions = font.render("Select Game Mode:", True, TEXT_COLOR)
    inst_rect = instructions.get_rect(center=(WIDTH // 2, 140))
    screen.blit(instructions, inst_rect)

    # Menu options with hover effect
    options = [
        ("1. Human vs Human", 200, "Practice with hints"),
        ("2. Human vs AI", 260, "Challenge the AI"),
        ("3. AI vs AI", 320, "Watch AI battle")
    ]

    for text, y_pos, desc in options:
        option_text = option_font.render(text, True, PLAYER1_COLOR)
        option_rect = option_text.get_rect(center=(WIDTH // 2, y_pos))
        screen.blit(option_text, option_rect)

        # Description
        desc_text = small_font.render(desc, True, SUBTITLE_COLOR)
        desc_rect = desc_text.get_rect(center=(WIDTH // 2, y_pos + 25))
        screen.blit(desc_text, desc_rect)

    # Difficulty selector
    pygame.draw.line(screen, MENU_HIGHLIGHT, (WIDTH // 2 -
                     150, 395), (WIDTH // 2 + 150, 395), 2)

    diff_label = font.render("AI Difficulty:", True, TEXT_COLOR)
    diff_rect = diff_label.get_rect(center=(WIDTH // 2, 425))
    screen.blit(diff_label, diff_rect)

    difficulties = ['Easy', 'Medium', 'Hard', 'Expert']
    diff_x_start = WIDTH // 2 - 200
    for i, diff in enumerate(difficulties):
        x_pos = diff_x_start + i * 100
        color = HINT_COLOR if diff.lower() == selected_difficulty else SUBTITLE_COLOR
        diff_text = small_font.render(diff, True, color)
        diff_rect = diff_text.get_rect(center=(x_pos, 460))
        screen.blit(diff_text, diff_rect)
        if diff.lower() == selected_difficulty:
            pygame.draw.circle(screen, HINT_COLOR, (x_pos, 475), 4)

    # Controls help
    help_text = small_font.render(
        "Press 1/2/3 for mode | E/M/H/X for difficulty", True, STATS_COLOR)
    help_rect = help_text.get_rect(center=(WIDTH // 2, 520))
    screen.blit(help_text, help_rect)

    # Footer
    footer = small_font.render(
        "Assignment II - Game AI with MCTS", True, SUBTITLE_COLOR)
    footer_rect = footer.get_rect(center=(WIDTH // 2, HEIGHT - 20))
    screen.blit(footer, footer_rect)

    pygame.display.update()


def select_game_mode():
    """
    Display menu and wait for user to select a game mode and difficulty.

    Returns:
        tuple: (game_mode, difficulty_level)
    """
    pygame.init()
    screen = pygame.display.set_mode(SIZE)
    pygame.display.set_caption("CarloConnect - Select Mode")
    font = pygame.font.SysFont("arial", 24)

    selected_mode = None
    selected_difficulty = DEFAULT_DIFFICULTY

    while selected_mode is None:
        draw_menu(screen, font, selected_difficulty)

        for event in pygame.event.get():
            if event.type == pygame.QUIT:
                pygame.quit()
                sys.exit()

            if event.type == pygame.KEYDOWN:
                # Mode selection
                if event.key == pygame.K_1:
                    selected_mode = MODE_HUMAN_VS_HUMAN
                elif event.key == pygame.K_2:
                    selected_mode = MODE_HUMAN_VS_AI
                elif event.key == pygame.K_3:
                    selected_mode = MODE_AI_VS_AI

                # Difficulty selection
                elif event.key == pygame.K_e:
                    selected_difficulty = 'easy'
                elif event.key == pygame.K_m:
                    selected_difficulty = 'medium'
                elif event.key == pygame.K_h:
                    selected_difficulty = 'hard'
                elif event.key == pygame.K_x:
                    selected_difficulty = 'expert'

    return selected_mode, selected_difficulty


# ============================================================
#              PART 7 - MAIN GAME LOOP WITH PYGAME
# ============================================================

def main():
    """
    Enhanced main function with animations, statistics, and smart AI features.

    Game behavior:
        - Select game mode and AI difficulty
        - Visual enhancements with glow effects and animations
        - Statistics tracking and display
        - Winning line animation
        - Smart AI with adjustable difficulty
        - Press R to restart, M for menu, S for stats
    """
    # Select game mode and difficulty
    game_mode, ai_difficulty = select_game_mode()
    ai_iterations = AI_DIFFICULTY[ai_difficulty]

    pygame.init()

    # Create the screen and set the title based on mode
    screen = pygame.display.set_mode(SIZE)
    difficulty_str = f" ({ai_difficulty.capitalize()})"
    if game_mode == MODE_HUMAN_VS_HUMAN:
        pygame.display.set_caption(
            f"CarloConnect - Human vs Human{difficulty_str}")
    elif game_mode == MODE_HUMAN_VS_AI:
        pygame.display.set_caption(
            f"CarloConnect - Human vs AI{difficulty_str}")
    else:
        pygame.display.set_caption(f"CarloConnect - AI vs AI{difficulty_str}")

    clock = pygame.time.Clock()
    font = pygame.font.SysFont("arial", 24)

    # Initialize game state and statistics
    state = Connect4State()
    stats = GameStats()
    game_over = False
    winning_positions = None
    animation_frame = 0

    # hint_col will store the column suggested by MCTS
    hint_col = None
    mcts_analytics = None  # Store MCTS analytics for display
    last_mcts_analytics = None  # Keep analytics even after game ends
    mcts_tree = None  # Store MCTS tree for reuse between moves

    # Message at the top of the screen
    if game_mode == MODE_HUMAN_VS_AI:
        message = "Your turn (Player 1 - Red) | Press R for Restart / M for Menu"
    elif game_mode == MODE_AI_VS_AI:
        message = "AI vs AI - Watch the battle! | Press R for Restart / M for Menu"
    else:
        message = "Player 1 turn | Press R for Restart / M for Menu"

    # Compute the first hint/move based on mode - all modes calculate initial analytics
    if game_mode == MODE_HUMAN_VS_HUMAN:
        hint_col, mcts_analytics, mcts_tree = mcts_search(state, n_iter=ai_iterations)
    elif game_mode == MODE_HUMAN_VS_AI:
        # Human plays first, so compute hint for human
        hint_col, mcts_analytics, mcts_tree = mcts_search(state, n_iter=ai_iterations)
    elif game_mode == MODE_AI_VS_AI:
        # Calculate initial analytics for first AI move
        hint_col, mcts_analytics, mcts_tree = mcts_search(state, n_iter=ai_iterations)

    # Timer for AI moves in AI vs AI mode - dynamic based on difficulty
    # Slower delay for harder difficulties to show the "thinking" process
    ai_move_delays = {'easy': 800, 'medium': 1200,
                      'hard': 1500, 'expert': 2000}
    ai_move_delay = ai_move_delays.get(ai_difficulty, 1200)  # milliseconds
    last_ai_move_time = pygame.time.get_ticks()

    running = True
    while running:
        # Increment animation frame
        animation_frame += 1

        # Limit the game loop speed to FPS frames per second
        clock.tick(FPS)

        # AI vs AI automatic play with timing
        if game_mode == MODE_AI_VS_AI and not game_over:
            current_time = pygame.time.get_ticks()
            if current_time - last_ai_move_time > ai_move_delay:
                # AI makes a move with timing
                import time
                start_time = time.time()
                ai_move, move_analytics, new_tree = mcts_search(
                    state, n_iter=ai_iterations, reuse_tree=mcts_tree)
                think_time = time.time() - start_time

                if ai_move is not None:
                    # Update analytics to show decision for this move
                    mcts_analytics = move_analytics
                    last_mcts_analytics = move_analytics  # Preserve for game end
                    
                    # Reuse tree: find child matching the move
                    if new_tree is not None:
                        for child in new_tree.children:
                            if child.move == ai_move:
                                mcts_tree = child
                                mcts_tree.parent = None  # Detach from old tree
                                break
                    else:
                        mcts_tree = None
                    
                    state.make_move(ai_move)
                    stats.record_move(
                        ai_move, state.current_player, think_time)
                    last_ai_move_time = current_time

                    # Check game status
                    winner = state.check_winner()
                    if winner == PLAYER1:
                        message = f"AI Player 1 (Red) wins in {len(stats.current_game_moves)} moves! [Col {ai_move}] | Press R for Restart / M for Menu"
                        winning_positions = state.get_winning_positions()
                        stats.record_game_end(winner)
                        game_over = True
                    elif winner == PLAYER2:
                        message = f"AI Player 2 (Yellow) wins in {len(stats.current_game_moves)} moves! [Col {ai_move}] | Press R for Restart / M for Menu"
                        winning_positions = state.get_winning_positions()
                        stats.record_game_end(winner)
                        game_over = True
                    elif state.is_full():
                        message = "It's a Draw! Well played! | Press R for Restart / M for Menu"
                        stats.record_game_end(None)
                        game_over = True
                    else:
                        current = state.current_player
                        message = f"AI Player {current}'s turn | Press R for Restart / M for Menu"

        # Handle events from Pygame (mouse, keyboard, window close)
        for event in pygame.event.get():
            if event.type == pygame.QUIT:
                # Window close button clicked
                running = False

            if event.type == pygame.KEYDOWN:
                # If player presses R, reset the game
                if event.key == pygame.K_r:
                    state = Connect4State()
                    stats.reset_game()
                    game_over = False
                    winning_positions = None
                    animation_frame = 0
                    last_ai_move_time = pygame.time.get_ticks()
                    last_mcts_analytics = None  # Reset preserved analytics
                    mcts_tree = None  # Reset tree on game restart

                    if game_mode == MODE_HUMAN_VS_AI:
                        message = "Your turn (Player 1 - Red) | Press R for Restart / M for Menu"
                        hint_col, mcts_analytics, mcts_tree = mcts_search(
                            state, n_iter=ai_iterations)
                    elif game_mode == MODE_AI_VS_AI:
                        message = "AI vs AI - Watch the battle! | Press R for Restart / M for Menu"
                        hint_col, mcts_analytics, mcts_tree = mcts_search(
                            state, n_iter=ai_iterations)
                    else:
                        message = "Player 1 turn | Press R for Restart / M for Menu"
                        hint_col, mcts_analytics, mcts_tree = mcts_search(
                            state, n_iter=ai_iterations)

                # If player presses M, return to menu
                if event.key == pygame.K_m:
                    pygame.quit()
                    main()  # Restart and show menu
                    return

                # If player presses H, calculate new hint (Human vs Human mode)
                if event.key == pygame.K_h and game_mode == MODE_HUMAN_VS_HUMAN and not game_over:
                    hint_col, mcts_analytics, mcts_tree = mcts_search(
                        state, n_iter=ai_iterations, reuse_tree=mcts_tree)
                    current = state.current_player
                    message = f"Player {current} - Hint updated! | Press R for Restart / M for Menu"

            if event.type == pygame.MOUSEBUTTONDOWN:
                # Only handle mouse clicks for human players
                if game_mode == MODE_AI_VS_AI:
                    continue  # No mouse input in AI vs AI mode

                # If mouse is clicked and the game is still running
                if not game_over:
                    # Get mouse position and convert to column index
                    x, _ = event.pos
                    col = x // SQUARESIZE

                    # Check that the chosen column is a legal move
                    legal_moves = state.get_legal_moves()
                    if col in legal_moves:
                        # Human vs AI mode - check if it's human's turn
                        if game_mode == MODE_HUMAN_VS_AI and state.current_player == PLAYER2:
                            # It's AI's turn, ignore human input
                            continue

                        # Apply this move and track it
                        # Reuse tree: find child matching the move
                        if mcts_tree is not None:
                            for child in mcts_tree.children:
                                if child.move == col:
                                    mcts_tree = child
                                    mcts_tree.parent = None  # Detach from old tree
                                    break
                            else:
                                # Move not in tree, reset
                                mcts_tree = None
                        
                        state.make_move(col)
                        stats.record_move(col, state.current_player)

                        # Check if this move wins the game
                        winner = state.check_winner()
                        if winner == PLAYER1:
                            winning_positions = state.get_winning_positions()
                            if game_mode == MODE_HUMAN_VS_AI:
                                message = f"You win in {len(stats.current_game_moves)} moves! [Col {col}] | Press R for Restart / M for Menu"
                            else:
                                message = f"Player 1 wins in {len(stats.current_game_moves)} moves! [Col {col}] | Press R for Restart / M for Menu"
                            last_mcts_analytics = mcts_analytics  # Preserve winning move analytics
                            stats.record_game_end(winner)
                            game_over = True
                            hint_col = None
                        elif winner == PLAYER2:
                            winning_positions = state.get_winning_positions()
                            if game_mode == MODE_HUMAN_VS_AI:
                                message = "AI wins! Better luck next time! | Press R for Restart / M for Menu"
                            else:
                                message = f"Player 2 wins in {len(stats.current_game_moves)} moves! [Col {col}] | Press R for Restart / M for Menu"
                            last_mcts_analytics = mcts_analytics  # Preserve winning move analytics
                            stats.record_game_end(winner)
                            game_over = True
                            hint_col = None
                        elif state.is_full():
                            # No more moves and no winner
                            message = "It's a Draw! | Press R for Restart / M for Menu"
                            stats.record_game_end(None)
                            game_over = True
                            hint_col = None
                        else:
                            # Game continues
                            if game_mode == MODE_HUMAN_VS_AI:
                                # After human move, AI should play
                                if state.current_player == PLAYER2:
                                    message = "AI is thinking... | Press R for Restart / M for Menu"
                                    hint_col = None
                                    mcts_analytics = None
                                    # Draw current state
                                    draw_board(screen, state, font, hint_col, message,
                                               stats, winning_positions, animation_frame, mcts_analytics, game_mode, state.current_player)
                                    pygame.display.update()

                                    # AI makes its move with timing
                                    import time
                                    start_time = time.time()
                                    ai_move, move_analytics, new_tree = mcts_search(
                                        state, n_iter=ai_iterations, reuse_tree=mcts_tree)
                                    think_time = time.time() - start_time

                                    if ai_move is not None:
                                        # Update analytics to show AI's decision
                                        mcts_analytics = move_analytics
                                        last_mcts_analytics = move_analytics  # Preserve analytics
                                        
                                        # Reuse tree: find child matching the move
                                        if new_tree is not None:
                                            for child in new_tree.children:
                                                if child.move == ai_move:
                                                    mcts_tree = child
                                                    mcts_tree.parent = None  # Detach from old tree
                                                    break
                                        else:
                                            mcts_tree = None
                                        
                                        state.make_move(ai_move)
                                        stats.record_move(
                                            ai_move, state.current_player, think_time)

                                        # Check if AI won
                                        winner = state.check_winner()
                                        if winner == PLAYER2:
                                            winning_positions = state.get_winning_positions()
                                            message = f"AI wins in {len(stats.current_game_moves)} moves! [Col {ai_move}] | Press R for Restart / M for Menu"
                                            stats.record_game_end(winner)
                                            game_over = True
                                            hint_col = None
                                        elif state.is_full():
                                            message = "It's a Draw! | Press R for Restart / M for Menu"
                                            stats.record_game_end(None)
                                            game_over = True
                                            hint_col = None
                                        else:
                                            message = "Your turn (Player 1 - Red) | Press R for Restart / M for Menu"
                                            # Calculate hint for human's next turn
                                            hint_col, mcts_analytics, mcts_tree = mcts_search(
                                                state, n_iter=ai_iterations, reuse_tree=mcts_tree)
                            else:
                                # Human vs Human mode
                                current = state.current_player
                                message = f"Player {current} - Calculating..."
                                # Recompute hint for next player after move
                                hint_col, mcts_analytics, mcts_tree = mcts_search(
                                    state, n_iter=ai_iterations, reuse_tree=mcts_tree)
                                message = f"Player {current} turn | Press R for Restart / M for Menu"

        # Draw the current frame with all enhancements
        # Use preserved analytics if game is over to show final move statistics
        display_analytics = mcts_analytics if not game_over else last_mcts_analytics
        draw_board(screen, state, font, hint_col, message,
                   stats, winning_positions, animation_frame, display_analytics, game_mode, state.current_player)

    # When running goes False, quit Pygame and exit the program
    pygame.quit()
    sys.exit()


# This ensures that main() is called only when this file is run directly,
# not when it is imported as a module in another script.
if __name__ == "__main__":
    main()
