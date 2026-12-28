# MealBridge AI - Architectural Decisions

## Project Foundation

- Development platform: Windows
- IDE: Visual Studio Code
- Project path: H:\MealBridge AI
- Python version: 3.13
- Version control: Git and GitHub

## Technology Decisions

- FastAPI for backend REST APIs.
- React and TypeScript for the user interface.
- Progressive Web App for mobile access.
- Neon PostgreSQL for cloud database storage.
- Twilio Conversation Relay for telephone voice interactions.
- Google Gemini for AI conversation and tool calling.
- SQLAlchemy and Alembic for database management.

## Security Decisions

- Never commit real credentials to Git.
- Store local secrets in an ignored .env file.
- Use isolated development and demonstration data.
- Use a shared backend for both web and voice operations.

## Participation

Individual project for the Twilio Voice AI Hackathon.