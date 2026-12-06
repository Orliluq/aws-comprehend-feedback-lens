# 🦙 AWS Comprehend Feedback Lens

<p align="center">
  <strong>Turn customer comments into useful signals.</strong>
  <br/>
  Convierte opiniones de clientes en información que puedes entender, explorar y utilizar para tomar mejores decisiones.
</p>

<p align="center">
  <a href="https://main.d26wqco59xozmt.amplifyapp.com">🚀 Live Demo</a> ·
  <a href="https://github.com/Orliluq/aws-comprehend-feedback-lens">💻 GitHub Repository</a>
</p>

<p align="center">
  <img alt="Next.js" src="https://img.shields.io/badge/Next.js-16-black?logo=next.js" />
  <img alt="TypeScript" src="https://img.shields.io/badge/TypeScript-5.8-3178C6?logo=typescript&logoColor=white" />
  <img alt="Python" src="https://img.shields.io/badge/Python-3.12-3776AB?logo=python&logoColor=white" />
  <img alt="AWS SAM" src="https://img.shields.io/badge/AWS-SAM-232F3E?logo=amazonaws" />
  <img alt="Amazon Comprehend" src="https://img.shields.io/badge/AI-Amazon%20Comprehend-FF9900?logo=amazonaws&logoColor=white" />
  <img alt="License" src="https://img.shields.io/badge/License-MIT-green.svg" />
</p>

---

## ✨ ¿Qué es Feedback Lens?

**Feedback Lens** es una aplicación full stack que analiza comentarios de clientes mediante inteligencia artificial y transforma texto libre en señales útiles.

La aplicación utiliza **Amazon Comprehend** para identificar el sentimiento de cada comentario y extraer frases clave. Los resultados se presentan en un dashboard interactivo que permite explorar, filtrar y exportar la información.

### ¿Qué puedes hacer?

| Funcionalidad | Descripción |
|---|---|
| 😊 Análisis de sentimiento | Clasifica comentarios como POSITIVE, NEGATIVE, NEUTRAL o MIXED. |
| 🔎 Extracción de frases clave | Identifica expresiones relevantes dentro de los comentarios. |
| 📊 Dashboard | Visualiza métricas y distribución de sentimientos. |
| 🧰 Filtros | Explora comentarios según sus resultados. |
| 📤 Exportación | Descarga los resultados en CSV o JSON. |
| 🌎 Multilenguaje | Procesa comentarios en inglés, español y portugués. |
| 🔐 Acceso privado | Utiliza Amazon Cognito y validación JWT en API Gateway. |

**Una decisión importante de arquitectura:** el CSV se procesa inicialmente en el navegador. Los comentarios se envían por HTTPS a la API para su análisis y los resultados regresan al cliente. El MVP no utiliza una base de datos ni S3 para almacenar los comentarios o resultados.

> 💡 Feedback Lens también es un laboratorio práctico de AI Engineering en AWS: identidad, API, serverless, permisos IAM, procesamiento de lenguaje natural, despliegue y seguridad.

## 🖥️ Demo

**Aplicación desplegada:**  
https://main.d26wqco59xozmt.amplifyapp.com

La aplicación requiere un usuario creado administrativamente en Amazon Cognito. No existe registro público de usuarios.

Para probar el análisis, utiliza el archivo de ejemplo:

`frontend/public/samples/demo-comments-es.csv`

---

## 🧭 Arquitectura

### 1. Vista general

La aplicación utiliza una arquitectura serverless. El frontend se aloja en AWS Amplify Hosting y se comunica con una API protegida mediante Amazon Cognito.

~~~mermaid
flowchart TB
    USER["👤 Usuario autorizado"]
    CSV["📄 Archivo CSV local"]

    subgraph FRONT["Frontend · AWS Amplify Hosting"]
        NEXT["🖥️ Next.js + TypeScript"]
        DASH["📊 Dashboard interactivo"]
    end

    subgraph SECURITY["Identidad y acceso"]
        COGNITO["🔐 Amazon Cognito<br/>User Pool + App Client"]
    end

    subgraph BACK["Backend · AWS Serverless"]
        API["🌐 API Gateway<br/>HTTP API + JWT + CORS"]
        LAMBDA["⚙️ AWS Lambda<br/>Python 3.12"]
    end

    COMPREHEND["🧠 Amazon Comprehend"]

    USER --> NEXT
    CSV --> NEXT
    NEXT <--> COGNITO
    NEXT -->|"HTTPS + Bearer JWT"| API
    API -->|"JWT válido"| LAMBDA
    LAMBDA -->|"Sentiment + Key Phrases"| COMPREHEND
    COMPREHEND --> LAMBDA
    LAMBDA -->|"Respuesta JSON"| API
    API --> NEXT
    NEXT --> DASH
~~~

### 2. Flujo de análisis

¿Qué sucede cuando una persona analiza un CSV?

~~~mermaid
sequenceDiagram
    autonumber
    actor User as Usuario
    participant Browser as Next.js
    participant Cognito as Amazon Cognito
    participant API as API Gateway
    participant Lambda as AWS Lambda
    participant Comprehend as Amazon Comprehend

    User->>Browser: Selecciona CSV e idioma
    Browser->>Browser: Valida archivo y comentarios
    User->>Browser: Inicia sesión
    Browser->>Cognito: Autenticación
    Cognito-->>Browser: Access Token JWT

    Browser->>API: OPTIONS (preflight CORS)
    API-->>Browser: 204 + cabeceras CORS

    Browser->>API: POST /analyze + Bearer JWT
    API->>API: Validación JWT
    API->>Lambda: Invocación autorizada

    Lambda->>Lambda: Valida solicitud y divide comentarios

    loop Lotes de hasta 25 comentarios
        Lambda->>Comprehend: BatchDetectSentiment
        Comprehend-->>Lambda: Sentimientos y puntuaciones
        Lambda->>Comprehend: BatchDetectKeyPhrases
        Comprehend-->>Lambda: Frases clave
    end

    Lambda-->>API: Resultados y resumen JSON
    API-->>Browser: HTTP Response
    Browser->>Browser: Actualiza dashboard
    Browser-->>User: Visualiza y exporta resultados
~~~

### 3. Servicios AWS utilizados

| Servicio | Responsabilidad |
|---|---|
| **AWS Amplify Hosting** | Aloja el frontend Next.js y permite desplegar desde GitHub. |
| **Amazon Cognito** | Administra usuarios, autenticación y sesiones. |
| **Amazon API Gateway** | Expone la HTTP API, valida JWT, configura CORS y throttling. |
| **AWS Lambda** | Valida y procesa solicitudes, coordinando las llamadas a Comprehend. |
| **Amazon Comprehend** | Realiza el análisis de sentimiento y extracción de frases clave. |
| **AWS SAM** | Define y despliega la infraestructura como código. |
| **AWS CloudFormation** | Administra los recursos creados por SAM. |
| **Amazon CloudWatch** | Recibe logs y métricas de ejecución de los servicios. |

### 4. Decisiones de arquitectura

- **Serverless:** no necesitamos administrar servidores para ejecutar el backend.
- **Sin persistencia en el MVP:** no se crea una base de datos ni se almacenan archivos en S3.
- **Identidad centralizada:** Cognito autentica al usuario y API Gateway valida el token antes de ejecutar Lambda.
- **Permisos mínimos:** Lambda recibe permisos para utilizar únicamente las operaciones batch necesarias de Comprehend.
- **Procesamiento por lotes:** los comentarios se agrupan para aprovechar las operaciones batch de Amazon Comprehend.
- **Un idioma por solicitud:** la aplicación utiliza el idioma seleccionado por el usuario; no realiza detección automática.

---

## 🧰 Stack tecnológico

### Frontend

- Next.js 16
- React 19
- TypeScript
- AWS Amplify JavaScript v6
- Papa Parse
- Recharts
- Zod

### Backend

- Python 3.12
- Boto3
- AWS Lambda
- Amazon API Gateway HTTP API
- Amazon Cognito
- Amazon Comprehend

### Infraestructura y despliegue

- AWS SAM
- AWS CloudFormation
- AWS Amplify Hosting
- GitHub

---

## 📁 Estructura del proyecto

~~~text
aws-comprehend-feedback-lens/
│
├── amplify.yml
│
├── backend/
│   ├── src/
│   │   ├── handler.py
│   │   ├── comprehend_service.py
│   │   ├── chunking.py
│   │   ├── validators.py
│   │   ├── response_mapper.py
│   │   └── __init__.py
│   │
│   ├── tests/
│   │   ├── test_chunking.py
│   │   ├── test_comprehend_service.py
│   │   └── test_handler.py
│   │
│   ├── requirements.txt
│   └── template.yaml
│
├── docs/
│   ├── architecture.md
│   ├── api-contract.md
│   ├── cost-and-security.md
│   └── technical-decisions.md
│
├── experiments/
│   ├── dataset/
│   │   └── labeled_comments.csv
│   ├── evaluate.py
│   ├── metrics.py
│   ├── test_metrics.py
│   └── README.md
│
└── frontend/
    ├── app/
    ├── components/
    │   ├── auth/
    │   ├── dashboard/
    │   ├── ui/
    │   └── upload/
    │
    ├── lib/
    ├── public/
    │   └── samples/
    │       └── demo-comments-es.csv
    │
    ├── types/
    ├── .env.example
    ├── package.json
    └── tsconfig.json
~~~

---

# 🚀 Construye el proyecto desde cero

Esta guía utiliza **Windows PowerShell** y la región `us-east-2` (Ohio) como referencia.

Puedes adaptar la región a tu cuenta AWS, manteniendo la configuración consistente entre los servicios.

## 1. Requisitos previos

Antes de comenzar, necesitas:

| Herramienta | Versión o requisito |
|---|---|
| Node.js | 20.9 o superior |
| npm | Incluido con Node.js |
| Python | 3.12 |
| AWS CLI | Versión actual |
| AWS SAM CLI | Versión actual |
| Git | Instalado y configurado |
| Cuenta AWS | Permisos para desplegar los recursos del template |
| GitHub | Acceso al repositorio |

Verifica las instalaciones:

~~~powershell
node --version
npm --version
python --version
aws --version
sam --version
git --version
~~~

### Configura el acceso a AWS

Autentica AWS CLI con el mecanismo de credenciales disponible en tu entorno.

Comprueba la identidad:

~~~powershell
aws sts get-caller-identity --profile <tu-perfil>
~~~

En los siguientes ejemplos, reemplaza `<tu-perfil>` por el perfil de AWS que hayas configurado.

**Nunca guardes claves de acceso, contraseñas o credenciales privadas dentro del repositorio.**

## 2. Clona el repositorio

~~~powershell
git clone https://github.com/Orliluq/aws-comprehend-feedback-lens.git

cd aws-comprehend-feedback-lens
~~~

El proyecto está organizado en dos aplicaciones principales:

- `frontend/`: interfaz de usuario.
- `backend/`: API y recursos AWS.

## 3. Despliega el backend con AWS SAM

El backend define y despliega:

- Amazon Cognito User Pool.
- Amazon Cognito App Client.
- API Gateway HTTP API.
- JWT Authorizer.
- AWS Lambda.
- IAM Execution Role.
- Ruta `POST /analyze`.

### Instala las dependencias

Desde la carpeta raíz:

~~~powershell
cd backend

python -m venv .venv

.\.venv\Scripts\Activate.ps1

python -m pip install -r requirements.txt
~~~

Si PowerShell impide activar el entorno virtual, revisa la política de ejecución de scripts de tu equipo antes de modificarla.

### Valida y construye

~~~powershell
sam validate --lint

sam build
~~~

### Despliega el stack

~~~powershell
sam deploy --guided --profile <tu-perfil> --region us-east-2
~~~

Durante el asistente de despliegue:

1. Define el nombre del stack, por ejemplo `feedback-lens`.
2. Selecciona `us-east-2`.
3. Configura el parámetro `AllowedOrigin`.
4. Para desarrollo local, utiliza `http://localhost:3000`.
5. Autoriza las capacidades IAM que solicita SAM.
6. Guarda la configuración del despliegue si el asistente lo propone.

### Outputs del despliegue

Al terminar, SAM mostrará los siguientes valores:

| Output | Uso |
|---|---|
| `AnalysisApiUrl` | URL base de API Gateway. |
| `UserPoolId` | Identificador del User Pool de Cognito. |
| `UserPoolClientId` | Identificador del cliente de Cognito. |
| `CognitoIssuer` | Emisor de los JWT. |

Puedes consultar los Outputs posteriormente:

~~~powershell
aws cloudformation describe-stacks `
  --stack-name feedback-lens `
  --region us-east-2 `
  --profile <tu-perfil> `
  --query "Stacks[0].Outputs"
~~~

**Importante:** el template utiliza `AllowAdminCreateUserOnly: true`. Los usuarios se crean desde Cognito; no existe registro público.

## 4. Crea un usuario de prueba en Cognito

Desde AWS Console:

1. Abre Amazon Cognito en la región donde desplegaste el stack.
2. Selecciona el User Pool `feedback-lens-users`.
3. Entra en **Users**.
4. Selecciona **Create user**.
5. Introduce el correo del usuario.
6. Genera una contraseña temporal y envía la invitación.
7. Verifica el correo según corresponda.
8. Inicia sesión desde Feedback Lens y establece una contraseña definitiva cuando Cognito lo solicite.

El frontend contempla:

- Inicio de sesión.
- Cambio obligatorio de contraseña temporal.
- Recuperación de contraseña.
- Cierre de sesión.
- Restauración de sesión.

## 5. Configura el frontend

Regresa a la raíz del repositorio y entra en `frontend/`:

~~~powershell
cd ../frontend

npm ci
~~~

Crea el archivo local de variables de entorno:

~~~powershell
Copy-Item .env.example .env.local
~~~

Edita `frontend/.env.local`:

~~~dotenv
NEXT_PUBLIC_API_URL=https://<api-id>.execute-api.us-east-2.amazonaws.com

NEXT_PUBLIC_COGNITO_USER_POOL_ID=us-east-2_<user-pool-id>

NEXT_PUBLIC_COGNITO_USER_POOL_CLIENT_ID=<app-client-id>
~~~

Reemplaza los valores por los Outputs reales del despliegue de SAM.

**Atención:** las variables que comienzan por `NEXT_PUBLIC_` son visibles para el navegador. Se utilizan para identificar los servicios públicos del cliente. Nunca incluyas claves IAM, contraseñas ni secretos en ellas.

### Ejecuta localmente

~~~powershell
npm run dev
~~~

Abre:

http://localhost:3000

Inicia sesión con el usuario creado en Cognito y carga:

`public/samples/demo-comments-es.csv`

## 6. Prueba el frontend antes de publicarlo

Ejecuta los controles de calidad:

~~~powershell
npm run typecheck

npm run lint

npm run build
~~~

Los tres comandos deben finalizar correctamente antes de desplegar el frontend.

## 7. Publica el frontend en AWS Amplify Hosting

El repositorio contiene `amplify.yml` en su raíz.

Este archivo indica a Amplify que el frontend está dentro de `frontend/`.

~~~yaml
version: 1
applications:
  - appRoot: frontend
    frontend:
      phases:
        preBuild:
          commands:
            - npm ci
        build:
          commands:
            - npm run build
      artifacts:
        baseDirectory: .next
        files:
          - '**/*'
      cache:
        paths:
          - node_modules/**/*
~~~

### Conecta GitHub con Amplify

Desde AWS Amplify Console:

1. Selecciona **Create new app**.
2. Elige GitHub como proveedor.
3. Autoriza la conexión con tu propia cuenta de GitHub.
4. Selecciona tu repositorio: `TU_USUARIO/TU_REPOSITORIO`.
5. Selecciona la rama que deseas desplegar, por ejemplo `main`.
6. Configura el directorio raíz de la aplicación **(App root)** como `frontend`.
7. Verifica que el comando de compilación sea `npm run build`.
8. Comprueba que el directorio de artefactos sea `.next`.

💡 **Importante:** utiliza tu propio repositorio de GitHub. No necesitas hacer cambios en el repositorio original de este tutorial para construir tu propia versión.

AWS Amplify utilizará el archivo `amplify.yml` incluido en la raíz de tu repositorio para configurar el proceso de construcción del frontend.

**No marques la opción de backend Amplify Gen 2.** En este proyecto el backend se despliega con AWS SAM.

### Configura las variables de entorno de Amplify

En la configuración avanzada de la aplicación, agrega:

| Variable | Valor |
|---|---|
| `NEXT_PUBLIC_API_URL` | URL de API Gateway |
| `NEXT_PUBLIC_COGNITO_USER_POOL_ID` | Output `UserPoolId` |
| `NEXT_PUBLIC_COGNITO_USER_POOL_CLIENT_ID` | Output `UserPoolClientId` |

Pulsa **Save and deploy**.

Amplify clonará el repositorio, instalará las dependencias, ejecutará el build y publicará el frontend.

Cuando termine, tendrás un dominio similar a:

`https://main.<app-id>.amplifyapp.com`

Guarda el dominio exacto: lo necesitaremos para configurar CORS.

## 8. Configura CORS para el dominio de Amplify

Este paso es esencial.

El parámetro `AllowedOrigin` de `backend/template.yaml` controla qué origen del frontend está autorizado para comunicarse con API Gateway.

La configuración de API Gateway debe conservar:

~~~yaml
CorsConfiguration:
  AllowOrigins:
    - !Ref AllowedOrigin
    - !Ref LocalDevOrigin
  AllowHeaders:
    - authorization
    - content-type
  AllowMethods:
    - OPTIONS
    - POST
  AllowCredentials: false
~~~

Para producción, actualiza el backend con el dominio real de Amplify.

Desde la carpeta `backend/`:

~~~powershell
sam build

sam deploy `
  --stack-name feedback-lens `
  --capabilities CAPABILITY_IAM `
  --region us-east-2 `
  --profile <tu-perfil> `
  --parameter-overrides AllowedOrigin=https://main.<app-id>.amplifyapp.com
~~~

Reemplaza `<app-id>` por el identificador de tu aplicación.

Si el stack utiliza otros parámetros personalizados, conserva sus valores al actualizarlo.

**No utilices `*` como origen permitido en la aplicación publicada.**

> ℹ️ La API admite dos orígenes: `AllowedOrigin` (dominio de Amplify) y `LocalDevOrigin` (por defecto `http://localhost:3000`), ambos sin `/` final, así el mismo stack sirve para desarrollo local y producción. `backend/samconfig.toml` ya pasa ambos para `sam deploy`.

### Verifica el preflight CORS

Desde PowerShell:

~~~powershell
curl.exe -i -X OPTIONS "https://<api-id>.execute-api.us-east-2.amazonaws.com/analyze" `
  -H "Origin: https://main.<app-id>.amplifyapp.com" `
  -H "Access-Control-Request-Method: POST" `
  -H "Access-Control-Request-Headers: authorization,content-type"
~~~

Una respuesta correcta debe incluir HTTP `204` o `200`, y cabeceras similares a:

~~~text
access-control-allow-origin: https://main.<app-id>.amplifyapp.com
access-control-allow-methods: OPTIONS,POST
access-control-allow-headers: authorization,content-type
~~~

CORS permite la comunicación desde el dominio configurado, pero **no reemplaza la autenticación**. La petición POST sigue necesitando un JWT válido de Cognito.

---

## 📄 Formato del archivo CSV

El CSV debe contener una columna obligatoria llamada `comment`.

La columna `id` es opcional.

Ejemplo:

~~~csv
id,comment
1,"El servicio fue excelente y recibí mi pedido rápido."
2,"La atención al cliente fue terrible."
3,"El producto llegó en buenas condiciones."
4,"Me encanta la calidad, pero el envío tardó demasiado."
~~~

El lector CSV normaliza los encabezados a minúsculas y elimina espacios adicionales.

## 📏 Límites del MVP

| Parámetro | Límite |
|---|---:|
| Tamaño máximo del CSV | 2 MB |
| Comentarios por solicitud | 250 |
| Tamaño máximo por comentario | 5.000 bytes UTF-8 |
| Documentos por llamada batch de Comprehend | 25 |
| Idiomas soportados | `en`, `es`, `pt` |

Cada solicitud utiliza un solo idioma. No se realiza detección automática.

---

## 🔌 Contrato de la API

### `POST /analyze`

**Endpoint:**

`https://<api-id>.execute-api.us-east-2.amazonaws.com/analyze`

**Autenticación:** Cognito JWT.

**Headers:**

~~~http
Content-Type: application/json
Authorization: Bearer <cognito-access-token>
~~~

### Ejemplo de solicitud

~~~json
{
  "languageCode": "es",
  "comments": [
    {
      "id": "1",
      "text": "El servicio fue excelente."
    },
    {
      "id": "2",
      "text": "La atención al cliente fue terrible."
    }
  ]
}
~~~

### Ejemplo de respuesta

~~~json
{
  "results": [
    {
      "id": "1",
      "text": "El servicio fue excelente.",
      "sentiment": "POSITIVE",
      "sentimentScore": {
        "Positive": 0.99,
        "Negative": 0.001,
        "Neutral": 0.008,
        "Mixed": 0.001
      },
      "keyPhrases": [
        "El servicio"
      ]
    }
  ],
  "summary": {
    "total": 1,
    "positive": 1,
    "negative": 0,
    "neutral": 0,
    "mixed": 0
  }
}
~~~

Los valores del ejemplo son ilustrativos. Las puntuaciones reales son devueltas por Amazon Comprehend.

Para conocer el esquema completo, consulta:

📘 [docs/api-contract.md](docs/api-contract.md)

### Códigos de respuesta

| Código | Significado |
|---|---|
| `200` | Análisis completado. |
| `400` | Solicitud inválida. |
| `401` | Token de autenticación ausente o inválido. |
| `403` | Solicitud no autorizada por el servicio. |
| `413` | Se superó el límite de comentarios. |
| `502` | Error de procesamiento de Comprehend. |
| `503` | Servicio temporalmente no disponible o throttling. |
| `500` | Error interno. |

---

## 🧪 Pruebas y calidad

El proyecto contiene pruebas unitarias para validar el procesamiento, los lotes, la respuesta del servicio y las solicitudes HTTP.

### Backend

Desde `backend/`:

~~~powershell
python -m pip install -r requirements.txt

python -m unittest discover -s tests -v

sam validate --lint

sam build
~~~

### Frontend

Desde `frontend/`:

~~~powershell
npm ci

npm run typecheck

npm run lint

npm run build
~~~

### Experimentos

Desde la raíz del repositorio:

~~~powershell
python -m unittest discover -s experiments -p "test_*.py" -v
~~~

---

## 🔬 Experimento adicional: Amazon Comprehend vs. SageMaker

El repositorio incluye una carpeta `experiments/` para comparar Amazon Comprehend con un endpoint SageMaker existente.

El experimento evalúa:

- Accuracy.
- Precision.
- Recall.
- F1-score.
- Latencia promedio.
- Matriz de confusión.

Este experimento es independiente de la aplicación principal. Feedback Lens no necesita un endpoint SageMaker para funcionar y el script de evaluación no crea ni administra endpoints.

Consulta:

🧪 [experiments/README.md](experiments/README.md)

---

## 🔐 Seguridad y privacidad

La seguridad forma parte del diseño, no es un añadido de último minuto.

- **Amazon Cognito:** administra la identidad y permite crear usuarios de forma administrativa.
- **API Gateway JWT Authorizer:** valida el token antes de permitir el acceso a la ruta protegida.
- **CORS restringido:** permite únicamente el origen configurado.
- **IAM:** Lambda utiliza un rol de ejecución con permisos para las operaciones batch de Comprehend.
- **HTTPS:** los comentarios se transmiten cifrados hacia la API.
- **Sin persistencia en el MVP:** no se crea almacenamiento de comentarios en S3 ni base de datos.
- **Variables de entorno:** nunca se deben almacenar secretos en variables `NEXT_PUBLIC_*`.
- **Logs:** evita registrar comentarios, tokens o cuerpos completos de solicitudes.

### Un detalle importante sobre los datos

Que la aplicación no guarde comentarios en una base de datos no significa que los comentarios no se procesen fuera del navegador. Para obtener el análisis, se envían a AWS Lambda y Amazon Comprehend.

Asegúrate de tener autorización para procesar esos datos y revisa las políticas de privacidad que correspondan a tu caso de uso.

## 💸 Costos de AWS

Los recursos utilizados pueden generar cargos:

- AWS Amplify Hosting.
- Amazon Cognito.
- Amazon API Gateway.
- AWS Lambda.
- Amazon Comprehend.
- CloudWatch.

Los costos dependen de la región, el volumen de uso y los precios vigentes.

Recomendaciones:

1. Configura AWS Budgets.
2. Crea alertas de costos.
3. Revisa métricas y logs.
4. Supervisa las llamadas a Amazon Comprehend.
5. Revisa los recursos activos cuando termines tus pruebas.

**El throttling de API Gateway ayuda a controlar el ritmo de las solicitudes, pero no constituye un límite de gasto.**

Consulta los precios vigentes:

💰 https://aws.amazon.com/pricing/

Para conocer los detalles de seguridad y costos, revisa:

📘 [docs/cost-and-security.md](docs/cost-and-security.md)

---

## 🗺️ Roadmap

### ✅ Implementado

- [x] Dashboard interactivo para visualizar resultados.
- [x] Análisis de sentimientos con Amazon Comprehend.
- [x] Extracción de frases clave (*Key Phrases*).
- [x] Soporte para inglés, español y portugués.
- [x] Procesamiento de comentarios por lotes.
- [x] Validación de archivos CSV y contenido.
- [x] Backend serverless con AWS Lambda.
- [x] API REST con Amazon API Gateway.
- [x] Autenticación y gestión de usuarios con Amazon Cognito.
- [x] Validación de tokens JWT.
- [x] Configuración CORS para el frontend.
- [x] Infraestructura como código con AWS SAM.
- [x] Despliegue del frontend con AWS Amplify Hosting.
- [x] Pruebas unitarias del backend y validaciones del frontend.

### 🚧 Mejoras implementadas (ver [roadmap-implementation.md](docs/roadmap-implementation.md))

- [x] **Observabilidad:** métricas de uso, monitoreo y dashboards con Amazon CloudWatch.
- [x] **Control de costos:** AWS Budgets y alertas de consumo configurados.
- [x] **Evaluación de modelos:** datasets etiquetados y métricas de calidad completas.
- [x] **Calidad del análisis:** análisis por idioma y detección de oportunidades de mejora.
- [x] **CI/CD:** pipeline automatizado con GitHub Actions para testing y despliegue.
- [x] **Insights inteligentes:** patrones, explicaciones y recomendaciones automáticas.
- [x] **Análisis de tendencias:** detección de temas recurrentes y cambios en percepción.
- [x] **Persistencia opcional:** almacenamiento en S3 de resultados e históricos.
- [x] **Experiencia multiusuario:** espacios de trabajo y separación de datos por usuario.
- [x] **Escalabilidad:** procesamiento asíncrono con SQS para volúmenes mayores.

📘 **Documentación completa:** [Roadmap de mejoras implementadas](docs/roadmap-implementation.md)

### 💡 Visión a futuro

Convertir Feedback Lens en una herramienta que no solo responda:

**¿Qué sienten nuestros clientes?**

Sino que también ayude a descubrir:

**¿Por qué lo sienten y qué podemos aprender de ello?**

---

## 📚 Documentación adicional

| Documento | Contenido |
|---|---|
| 🏗️ [Arquitectura](docs/architecture.md) | Componentes y flujo de datos. |
| 🔌 [Contrato API](docs/api-contract.md) | Solicitudes, respuestas y errores. |
| 🔐 [Costos y seguridad](docs/cost-and-security.md) | Privacidad, permisos, exposición y costos. |
| 🧠 [Decisiones técnicas](docs/technical-decisions.md) | Justificación de las decisiones del MVP. |
| 🧪 [Experimentos](experiments/README.md) | Comparación de modelos y métricas. |

## 🤝 Contribuciones

Las ideas, mejoras y reportes de errores son bienvenidos.

Si encuentras un problema o tienes una propuesta, abre un issue para discutirla antes de enviar un pull request.

## 📜 Licencia

Este proyecto está publicado bajo la licencia [MIT](LICENSE).

---

<p align="center">
  Hecho con ☕, curiosidad y muchas ganas de aprender AWS.
  <br/><br/>
  <strong>Build with purpose. Learn by shipping. 🦙</strong>
</p>