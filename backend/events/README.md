# Test Events

Esta carpeta contiene eventos de prueba para la función Lambda de análisis de comentarios.

## Archivos disponibles

### ✅ test-event.json
Evento de prueba principal con 4 comentarios en español (POSITIVE, NEGATIVE, NEUTRAL, MIXED).

**Uso:**
```powershell
sam local invoke AnalyzeCommentsFunction -e events/test-event.json
```

### 🌍 test-event-pt.json
Evento de prueba con comentarios en portugués.

**Uso:**
```powershell
sam local invoke AnalyzeCommentsFunction -e events/test-event-pt.json
```

### 🌍 test-event-en.json
Evento de prueba con comentarios en inglés.

**Uso:**
```powershell
sam local invoke AnalyzeCommentsFunction -e events/test-event-en.json
```

### ❌ test-event-invalid.json
Evento de prueba con datos inválidos para verificar validación de errores.

**Uso:**
```powershell
sam local invoke AnalyzeCommentsFunction -e events/test-event-invalid.json
```

### 🔄 test-event-options.json
Evento OPTIONS para verificar el manejo de CORS preflight.

**Uso:**
```powershell
sam local invoke AnalyzeCommentsFunction -e events/test-event-options.json
```

## Ejecutar pruebas

### Invocar función localmente

```powershell
# Español
sam local invoke AnalyzeCommentsFunction -e events/test-event.json

# Inglés
sam local invoke AnalyzeCommentsFunction -e events/test-event-en.json

# Portugués
sam local invoke AnalyzeCommentsFunction -e events/test-event-pt.json

# Validación de errores
sam local invoke AnalyzeCommentsFunction -e events/test-event-invalid.json

# Preflight CORS
sam local invoke AnalyzeCommentsFunction -e events/test-event-options.json
```

### Iniciar API local

```powershell
sam local start-api
```

Luego puedes probar con curl o Postman:

```powershell
# POST a la API local
curl -X POST http://localhost:3000/analyze `
  -H "Content-Type: application/json" `
  -d '{\"languageCode\":\"es\",\"comments\":[{\"id\":\"1\",\"text\":\"El servicio fue excelente\"}]}'
```

## Estructura de un evento

```json
{
  "body": "{\"languageCode\":\"es\",\"comments\":[...]}",
  "requestContext": {
    "http": {
      "method": "POST"
    },
    "authorizer": {
      "jwt": {
        "claims": {
          "cognito:username": "test-user"
        }
      }
    }
  },
  "headers": {
    "content-type": "application/json"
  },
  "isBase64Encoded": false
}
```

## Respuesta esperada

La función Lambda debería devolver:

```json
{
  "statusCode": 200,
  "headers": {
    "Content-Type": "application/json; charset=utf-8",
    "Access-Control-Allow-Origin": "...",
    "Access-Control-Allow-Headers": "content-type",
    "Access-Control-Allow-Methods": "OPTIONS,POST"
  },
  "body": "{\"results\":[...],\"summary\":{...},\"insights\":{...},\"trends\":{...}}"
}
```

## Crear eventos personalizados

Puedes crear tus propios eventos de prueba siguiendo el formato de los existentes:

1. Copia un archivo de evento existente
2. Modifica el `languageCode` y `comments`
3. Guarda con un nombre descriptivo
4. Ejecuta con `sam local invoke`

## Notas

- **languageCode**: Debe ser `en`, `es` o `pt`
- **comments**: Array de objetos con `id` (opcional) y `text` (requerido)
- **Límite**: Máximo 250 comentarios por solicitud
- **Tamaño**: Máximo 5,000 bytes por comentario

## Troubleshooting

### Error: "Docker not found"
SAM Local requiere Docker para ejecutar funciones localmente. Instala Docker Desktop desde: https://www.docker.com/products/docker-desktop

### Error: "Port 3000 is already in use"
Especifica un puerto diferente:
```powershell
sam local start-api --port 3001
```

### Error de credenciales AWS
Las invocaciones locales pueden necesitar credenciales AWS para acceder a Comprehend:
```powershell
aws configure
```

O configura variables de entorno:
```powershell
$env:AWS_ACCESS_KEY_ID="your-key"
$env:AWS_SECRET_ACCESS_KEY="your-secret"
$env:AWS_DEFAULT_REGION="us-east-2"
```
