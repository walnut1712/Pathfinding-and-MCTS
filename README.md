# Connect4 with Monte Carlo Tree Search (MCTS)

A Connect Four implementation using Monte Carlo Tree Search AI with three game modes.

## Features

### Three Game Modes:

1. **Human vs Human** - Two human players with MCTS hints (green markers)
2. **Human vs AI** - Play against an MCTS-powered AI opponent
3. **AI vs AI** - Watch two AI agents battle each other

## Requirements

```bash
pip install pygame
```

## How to Run

```bash
python connect4_mcts.py
```

## Game Controls

### Menu Screen

- Press **1** for Human vs Human mode
- Press **2** for Human vs AI mode (you play as Red/Player 1)
- Press **3** for AI vs AI mode (automated gameplay)

### During Gameplay

- **Mouse Click** - Click on a column to drop your piece (Human modes)
- **R** - Restart the current game
- **M** - Return to main menu to select a different mode
- **ESC/Close Window** - Exit the game

## Game Rules

Connect Four is played on a 7×6 grid. Players alternate dropping colored discs into columns. The disc falls to the lowest available position in that column.

**Win Condition:** Connect four of your discs in a row - horizontally, vertically, or diagonally.

**Draw:** If the board fills up with no winner, the game is a draw.

## MCTS Implementation

The AI uses Monte Carlo Tree Search with the following components:

### 1. **Selection**

Uses UCT (Upper Confidence bound applied to Trees) formula to balance exploration and exploitation:

```
UCT = wins/visits + c * sqrt(2 * ln(parent_visits) / visits)
```

### 2. **Expansion**

Creates new child nodes for unexplored legal moves.

### 3. **Simulation (Rollout)**

Plays random games from the current position to estimate move quality.

### 4. **Backpropagation**

Updates visit counts and win statistics up the tree.

### Parameters

- **Iterations**: 400 MCTS iterations per move
- **Exploration Constant**: 1.4 (sqrt(2))

## Game Modes Details

### Human vs Human

- Both players control their moves with mouse clicks
- Green hint markers show MCTS-suggested best moves for the current player
- Useful for learning optimal strategies

### Human vs AI

- You play as Player 1 (Red pieces)
- AI plays as Player 2 (Yellow pieces)
- AI thinks briefly before making its move
- Green hints help you compete against the AI

### AI vs AI

- Both players are controlled by MCTS
- Moves are made automatically with a 1-second delay between turns
- Watch and learn from two AI agents playing optimally
- Great for understanding MCTS strategy

## Color Scheme

- **Board**: Blue
- **Player 1**: Red
- **Player 2**: Yellow
- **Hints**: Green (shown in Human modes)
- **Background**: Black
- **Text**: White

## Technical Details

### Game State

- 6 rows × 7 columns board
- State representation includes current board and active player
- Cloning support for MCTS tree exploration

### AI Strategy

The MCTS algorithm builds a search tree where:

- Nodes represent game states
- Edges represent possible moves
- Statistics guide which branches to explore more deeply
- More iterations = stronger AI (but slower)

### Performance

- 400 iterations provides strong gameplay while maintaining reasonable speed
- Typical move time: < 1 second on modern hardware
- Can be adjusted by changing `n_iter` parameter in `mcts_search()` calls

## Code Structure

- **Connect4State**: Game state management and rules
- **MCTSNode**: Tree node for search algorithm
- **mcts_search()**: Main MCTS algorithm implementation
- **select_game_mode()**: Menu system
- **main()**: Game loop handling all three modes
- **draw_board()**: Pygame rendering

## Future Enhancements

Possible improvements:

- Adjustable AI difficulty (vary MCTS iterations)
- Move history and undo functionality
- Save/load game states
- Performance optimizations (parallel MCTS)
- Neural network evaluation instead of random rollouts
- Opening book for common positions

## Assignment Completion

This implementation fulfills the assignment requirements:

- ✅ Human vs AI gameplay scene
- ✅ AI vs AI gameplay scene
- ✅ MCTS algorithm implementation
- ✅ Working Connect Four game logic
- ✅ Graphical interface with Pygame

## Credits

Original starter code structure adapted for full MCTS implementation with multiple game modes.
