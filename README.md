# 🎰 Jugada Perfecta - Predicción Profesional de Ruleta

## Descripción

Aplicación web profesional para predicción de ruleta utilizando inteligencia artificial avanzada. Cuenta con una interfaz moderna y elegante con efectos glassmorphism y múltiples proveedores de IA.

## 🚀 Características

- **Interfaz Profesional**: Diseño moderno con efectos glassmorphism y animaciones suaves
- **IA Múltiple**: Integración con OpenAI, Groq y Gemini para predicciones precisas
- **Autenticación Firebase**: Sistema seguro de usuarios
- **Predicciones Avanzadas**: Análisis de columnas, colores, altos/bajos y dobles
- **Responsive Design**: Optimizado para todos los dispositivos

## 📋 Instalación

### 1. Clonar el repositorio
```bash
git clone https://github.com/Sebastian245675/roulette.git
cd roulette
```

### 2. Configurar variables de entorno
```bash
# Copiar el archivo de ejemplo
cp .env.example .env

# Editar .env con tus credenciales reales
```

### 3. Configurar Firebase
- Crear proyecto en Firebase Console
- Descargar credenciales del service account
- Reemplazar el contenido de `backend/keybd.json` con las credenciales reales

### 4. Instalar dependencias del frontend
```bash
cd frontend
npm install
```

### 5. Instalar dependencias del backend
```bash
cd backend
pip install -r requirements.txt
```

## 🔧 Configuración de Variables de Entorno

Crear archivo `.env` en la raíz del proyecto:

```env
# API Keys para servicios de IA
GROQ_API_KEY=tu_groq_api_key_aqui
OPENAI_API_KEY=tu_openai_api_key_aqui
GEMINI_API_KEY=tu_gemini_api_key_aqui

# Configuración de Firebase
FIREBASE_PROJECT_ID=tu_project_id
FIREBASE_PRIVATE_KEY_ID=tu_private_key_id
FIREBASE_PRIVATE_KEY=tu_private_key
FIREBASE_CLIENT_EMAIL=tu_client_email
FIREBASE_CLIENT_ID=tu_client_id
```

## 🏃‍♂️ Ejecutar la Aplicación

### Frontend (React)
```bash
cd frontend
npm start
```

### Backend (FastAPI)
```bash
cd backend
python server.py
```

O desde la raíz:
```bash
python server.py
```

## 🛠️ Tecnologías Utilizadas

- **Frontend**: React.js, Tailwind CSS, JavaScript
- **Backend**: FastAPI, Python
- **Base de Datos**: Firebase, MongoDB
- **IA**: OpenAI GPT, Groq, Google Gemini
- **Autenticación**: Firebase Auth

## 📁 Estructura del Proyecto

```
roulette/
├── frontend/                 # Aplicación React
│   ├── src/
│   │   ├── home.js          # Página principal
│   │   └── ...
├── backend/                 # Servidor FastAPI
│   ├── server.py           # Servidor principal
│   ├── keybd.json          # Credenciales Firebase (template)
│   └── requirements.txt    # Dependencias Python
├── .env.example            # Ejemplo de variables de entorno
└── README.md              # Este archivo
```

## 🔒 Seguridad

- Las credenciales están excluidas del repositorio
- Usar variables de entorno para configuración sensible
- Firebase Service Account para autenticación segura

## 🤝 Contribución

1. Fork del proyecto
2. Crear rama para feature (`git checkout -b feature/AmazingFeature`)
3. Commit de cambios (`git commit -m 'Add some AmazingFeature'`)
4. Push a la rama (`git push origin feature/AmazingFeature`)
5. Abrir Pull Request

## 📄 Licencia

Proyecto bajo Licencia MIT. Ver `LICENSE` para más detalles.
