```markdown
# 🇮🇳 IndianCityRush

🏙️ **3D Endless Runner Game Inspired by Indian City Streets**  
🎮 Built with Python and Ursina Engine  
🛣️ Dodge traffic, collect coins, jump over obstacles, and race through an Indian-inspired city!

---

## 🚀 Project Overview

**IndianCityRush** is a 3D endless runner game inspired by popular endless runner games such as Subway Surfers, featuring an Indian city environment.

The player runs through a continuously moving city road, avoids traffic and obstacles, collects coins, and uses power-ups to survive longer and achieve a higher score.

The game combines endless-runner mechanics with an Indian urban environment featuring roads, buildings, trees, traffic, road signs, and street elements.

---

## 🎮 Gameplay

The player runs through an endless road while the environment continuously moves forward.

Players must:

- Move between lanes to avoid obstacles.
- Jump over barriers and other obstacles.
- Slide under low obstacles.
- Collect coins while running.
- Use power-ups to gain temporary advantages.
- Avoid collisions with traffic and obstacles.
- Beat their previous high score and distance.

---

## 🔄 Game Workflow

```text
        🏙️ Indian City Environment
                  ↓
          🏃 Endless Running
                  ↓
        ↔️ Lane Movement
                  ↓
       🚧 Avoid Obstacles
                  ↓
         🪙 Collect Coins
                  ↓
        ⚡ Use Power-Ups
                  ↓
       📊 Score & Distance
                  ↓
       🏆 Beat Best Records
```

---

## ✨ Features

### 🏃 Endless Runner Gameplay

- Continuous forward-running gameplay
- Endless road and environment movement
- Increasing gameplay difficulty
- Lane-based movement system
- Smooth player movement

### ↔️ Lane Switching

- Three-lane movement system
- Move left and right between lanes
- Keyboard-controlled lane switching
- Responsive movement controls

### 🚧 Obstacles & Traffic

- 🚗 Cars
- 🏍️ Bikes
- 🚌 Buses
- 🚧 Barriers
- 🛑 Road obstacles
- 🚂 Train obstacles
- ⬇️ Low obstacles for sliding

### 🦘 Player Actions

- Jump
- Slide
- Lane switching
- Collision detection
- Game-over handling

### 🪙 Coin System

- Collect coins during gameplay
- Coin collection tracking
- Lifetime coin counter
- Coin-based gameplay rewards

### ⚡ Power-Ups

- 🧲 Coin Magnet – attracts nearby coins
- ✖️ Score Multiplier – increases score multiplier
- 🛡️ Shield – provides protection against collisions
- 🛹 Hoverboard – temporary protection/gameplay ability
- 🚀 Hover/Boost-style power-up mechanics

### 📊 Game Progression

- Score tracking
- Distance tracking
- Increasing world speed
- Difficulty progression
- Best score tracking
- Best distance tracking

### 🖥️ Game Interface

- Main menu
- Play button
- Pause functionality
- Game-over screen
- Restart functionality
- Score display
- Coin counter
- Power-up indicators

### 💾 Save System

- Persistent best score
- Best distance
- Lifetime coin records
- Local save-data storage

---

## 🎮 Controls

| Key | Action |
|---|---|
| A / ← | Move Left |
| D / → | Move Right |
| Space | Jump |
| S / ↓ | Slide |
| P | Pause / Resume |
| Enter | Restart / Play |
| Escape | Pause / Exit menu |

> Controls may vary depending on the current game implementation.

---

## 🏙️ Indian City Environment

The game features an Indian-inspired urban road environment designed to create an immersive endless-running experience.

### Environment Elements

- 🛣️ Asphalt roads
- 🟡 Road borders
- ⚪ Lane markings
- 🏢 City buildings
- 🌳 Trees
- 💡 Streetlights
- 🚦 Traffic signals
- 🛑 Road signs
- 🚗 Indian city traffic-inspired vehicles

The environment is designed to simulate the feeling of running through an Indian city while avoiding traffic and obstacles.

---

## ⚡ Power-Up System

| Power-Up | Description |
|---|---|
| 🧲 Magnet | Attracts nearby coins |
| ✖️ Multiplier | Boosts score |
| 🛡️ Shield | Protects the player from collisions |
| 🛹 Hoverboard | Provides temporary protection and a special gameplay effect |

Power-ups provide temporary abilities that help players survive longer and collect more rewards.

---

## 🧠 Game Mechanics

### 1️⃣ Endless World Movement

The player stays within the gameplay area while the world and obstacles move continuously to simulate forward running.

### 2️⃣ Lane Switching

The road contains three lanes. The player can move left or right to avoid obstacles and collect coins.

### 3️⃣ Jumping

The player can jump to avoid obstacles placed on the ground.

### 4️⃣ Sliding

The player can slide under low obstacles.

### 5️⃣ Collision Detection

The game detects collisions between the player and obstacles. Collisions can trigger game-over or protection mechanics depending on the active power-up.

### 6️⃣ Coin Collection

Coins can be collected during gameplay and contribute to the player's coin total.

### 7️⃣ Difficulty Progression

The game increases its difficulty by adjusting gameplay speed and progression over time.

### 8️⃣ Save Data

The game stores important gameplay records locally, including best score, best distance, and lifetime coins.

---

## 🛠️ Technologies Used

### Programming Language

🐍 Python

### Game Engine

🎮 Ursina Engine

### 3D Engine / Rendering

- Panda3D
- Ursina Entity System
- 3D Rendering

### 3D Assets

- Blender
- GLB / glTF Models
- 3D Character Models
- Environment Models

### Development Tools

- Visual Studio Code
- Git
- GitHub
- Python Virtual Environment

---

## 📁 Project Structure

```text
IndianCityRush/
│
├── main.py
│
├── assets/
│   ├── models/
│   │   ├── player/
│   │   ├── buildings/
│   │   ├── trees/
│   │   ├── vehicles/
│   │   └── obstacles/
│   │
│   ├── textures/
│   │   ├── road_texture.jpg
│   │   └── ...
│   │
│   ├── sounds/
│   │
│   └── icons/
│
├── save_data.json
│
├── requirements.txt
│
├── README.md
│
└── ...
```

> The project structure may change as new game features and assets are added.

---

## 💻 Installation & Setup

### 1️⃣ Clone the Repository

```bash
git clone https://github.com/shekinapilla4809/IndianCityRush.git
```

### 2️⃣ Open the Project Folder

```bash
cd IndianCityRush
```

### 3️⃣ Create a Virtual Environment

```bash
python -m venv venv
```

### 4️⃣ Activate the Virtual Environment

#### Windows

```bash
venv\Scripts\activate
```

#### Linux / macOS

```bash
source venv/bin/activate
```

### 5️⃣ Install Dependencies

```bash
pip install ursina
```

If the project contains a `requirements.txt` file:

```bash
pip install -r requirements.txt
```

### 6️⃣ Run the Game

```bash
python main.py
```

The game window will open and the application will start.

---

## 🖥️ System Requirements

| Component | Requirement |
|---|---|
| Operating System | Windows / Linux |
| Python | Python 3.12 recommended |
| Game Engine | Ursina |
| Graphics | OpenGL-compatible graphics |
| RAM | 8 GB recommended |
| Storage | Depends on game assets |

---

## 🎯 Problem Statement

Traditional endless runner games often feature generic environments.

There is an opportunity to create an endless runner experience inspired by Indian streets, traffic, city architecture, road signs, and familiar urban environments.

The project aims to combine familiar endless runner mechanics with an Indian city-inspired atmosphere.

---

## 💡 Proposed Solution

IndianCityRush provides a 3D endless runner experience where players run through an Indian-inspired city environment while avoiding traffic and obstacles.

The game includes:

- Endless running mechanics
- Lane switching
- Jumping and sliding
- Traffic and obstacles
- Coin collection
- Power-ups
- Score and distance tracking
- Difficulty progression
- Persistent player records

The project focuses on creating an engaging endless-running experience while exploring 3D game development using Python.

---

## 🚧 Development Status

**Status: In Development 🚧**

### Implemented Gameplay Systems

- [x] 3D game environment
- [x] Player character model
- [x] Lane-based movement
- [x] Endless world movement
- [x] City environment elements
- [x] Traffic and obstacles
- [x] Collision detection
- [x] Game-over system
- [x] Restart functionality
- [x] Main menu
- [x] Pause functionality
- [x] Jump mechanics
- [x] Slide mechanics
- [x] Coin collection
- [x] Score tracking
- [x] Distance tracking
- [x] Power-up system
- [x] Best score saving
- [x] Best distance saving
- [x] Lifetime coin tracking

### Future Enhancements

- [ ] More Indian city environments
- [ ] Hyderabad, Mumbai, Chennai and Delhi-inspired maps
- [ ] More player characters
- [ ] Character selection
- [ ] More vehicle types
- [ ] Additional obstacle variations
- [ ] More power-ups
- [ ] Sound effects and background music
- [ ] Improved animations
- [ ] Mobile touch controls
- [ ] Android version
- [ ] Windows standalone game
- [ ] Improved graphics and environment assets
- [ ] Missions and achievements
- [ ] Leaderboard system

---

## 📸 Screenshots

Add gameplay screenshots here as the project develops.

### Main Menu

<!-- Add screenshot here -->

### Gameplay

<!-- Add screenshot here -->

### Obstacles & Traffic

<!-- Add screenshot here -->

### Coin Collection & Power-Ups

<!-- Add screenshot here -->

---

## 🎥 Gameplay Video

Gameplay videos and future updates can be shared here.

<!-- Add gameplay video link here -->

---

## 👩‍💻 Developer

**Shekina Pilla**

B.Tech – Computer Science & Engineering  
(Data Science)

### Areas of Interest

- 🎮 Game Development
- 🏙️ 3D Environment Design
- 🎨 3D Animation
- 🤖 Artificial Intelligence
- 💻 Software Development
- 🐍 Python Programming

---

## 🙏 Acknowledgements

This project uses and is inspired by technologies and resources from:

- Python
- Ursina Engine
- Panda3D
- Blender
- Open-source 3D assets and development resources

---

## 📜 License

This project is developed for educational and personal game-development purposes.

---

## ⭐ Support

If you find this project interesting, please consider giving the repository a ⭐ Star.

Thank you for checking out **IndianCityRush!** 🇮🇳🏙️🎮
```
