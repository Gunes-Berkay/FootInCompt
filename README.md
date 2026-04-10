# FootInComp

A full-stack football knowledge quiz application built with Django (backend) and React + Vite (frontend).

## Features
- **High-Low Quiz**: Compare players by market value and career stats.
- **Stats Quiz**: Guess the top players, managers, and teams in various statistical categories.
- **Lineup Guesser**: Identify the hidden player in a historical match's starting lineup.
- **Match Events**: Figure out who scored goals or received cards in specific matches.
- **Tournament Bracket**: Complete the missing teams in standard tournament brackets.
- **Transfers Quiz**: Compare highest team transfer spends and biggest single transfers.
- **Player Finder**: Guess the player based on progressively revealed clues.

## Project Structure
- `Backend/`: Django server providing REST API endpoints (SQLite database).
- `Frontend/`: React application using Vite and CSS design system.
- `datasets/`: Initial football historical data in CSV format.

## Getting Started

### Local Setup
1. **Backend**:
   ```bash
   cd Backend
   python -m venv venv
   # Ensure you activate your virtual environment
   pip install -r requirements.txt
   python manage.py makemigrations
   python manage.py migrate
   
   # Load the initial database data from CSVs (can be time consuming)
   python manage.py import_data 
   
   python manage.py runserver 8000
   ```
2. **Frontend**:
   ```bash
   cd Frontend
   npm install
   npm run dev
   ```

### Docker Setup
For a simplified deployment and containerized development environment, you can use Docker Compose. Make sure Docker is installed on your system.

```bash
docker-compose up --build
```
This will build and start both the backend server (available at port 8000) and the frontend application (available at port 5173). 

**Note for initial database setup on Docker:**
After the containers are successfully launched for the first time, you will need to populate the backend database using the CSV datasets:
```bash
docker-compose exec backend python manage.py makemigrations
docker-compose exec backend python manage.py migrate
docker-compose exec backend python manage.py import_data
```

## License
MIT License. See `LICENSE` for more information.
