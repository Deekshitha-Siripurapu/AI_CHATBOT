# Premium SLM AI Assistant Chatbot

A sleek, responsive, and advanced Single-Page Application (SPA) chatbot workspace built with a Flask backend, MongoDB database, and OpenRouter API integration. It includes premium features like user authentication, context memory, responsive sliding layout, and dynamic theme switching.

---

## Key Features

- **Personalized Workspace**: Dynamically greets the user (e.g., *Welcome, Username. How can I assist you today?*) once logged in.
- **Collapsible Sidebar**: A premium, smooth-sliding collapsible sidebar on desktop using `panel-left` layouts, maximizing user screen real estate.
- **Authentication System**: Secure JWT-based registration and login flows, including persistent session management and a functional logout mechanism.
- **OpenRouter AI client**: Supports streaming responses token-by-token using the OpenRouter API models, including fallback fail-safes.
- **Global ObjectId Serialization**: Transparent serialization for MongoDB `ObjectId` types to prevent Flask backend crashes.
- **Responsive Theme Layer**: Glassmorphism aesthetic with fully responsive designs and a dynamic theme switcher (dark/light mode).

---

## Technology Stack

- **Backend**: Python 3.x, Flask, PyMongo (MongoDB Client), PyJWT (Authentication), dotenv.
- **Frontend**: Vanilla Javascript (asynchronous AJAX calls), Vanilla CSS, Lucide Icons, Marked (Markdown compiler), Prism.js (Syntax highlighting), KaTeX (Mathematical rendering).
- **AI Models Integration**: OpenRouter SDK / OpenAI API Client.

---

## Setup & Installation

### 1. Prerequisites
Ensure you have Python 3.8+ installed on your system. You will also need a MongoDB database instance (local or MongoDB Atlas cluster) and an OpenRouter API key.

### 2. Configure Environment Variables
Create a `.env` file in the project root directory (you can use `.env.example` as a template) and add the following keys:

```env
OPENROUTER_API_KEY=your-openrouter-api-key
MONGO_URI=your-mongodb-connection-string
DB_NAME=ai_assistant
```

### 3. Install Dependencies
Run the following command to install all required libraries:

```bash
pip install -r requirements.txt
```

### 4. Run the Application
Start the local development server:

```bash
python app.py
```

The application will be accessible at: [http://127.0.0.1:5000](http://127.0.0.1:5000)

---

## Project Structure

```
├── app/
│   ├── controllers/      # Route logic handlers (auth, chat, settings)
│   ├── database/         # MongoDB connection managers
│   ├── middleware/       # Authentication filters (JWT validators)
│   ├── models/           # MongoDB document schemas (user, settings, chat)
│   ├── routes/           # API Blueprint endpoint definitions
│   └── services/         # OpenRouter integrations and text extractors
├── static/
│   ├── css/              # Core stylesheets (theme.css)
│   └── js/               # Client-side scripts (chat.js, auth.js, voice.js)
├── templates/            # HTML Jinja2 templates (index.html, login.html)
├── tests/                # Automated unit tests
├── app.py                # Main application entrypoint
├── requirements.txt      # Project packages dependencies list
└── README.md             # Project documentation
```
