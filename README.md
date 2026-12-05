# AWS Comprehend Feedback Lens

Analiza comentarios de clientes con Amazon Comprehend. El dashboard procesa un CSV en el navegador, presenta sentimientos y frases clave y permite filtrar o exportar los resultados. El MVP no guarda comentarios ni requiere una base de datos.

## Estructura

- `frontend/`: Next.js, TypeScript y dashboard.
- `backend/`: AWS Lambda, Boto3, validacion y plantilla AWS SAM.
- `experiments/`: evaluacion comparativa de Comprehend y un endpoint SageMaker existente.
- `docs/`: arquitectura, API, decisiones tecnicas, costos y seguridad.

## Requisitos

- Node.js 20.9 o posterior y npm.
- Python 3.12 para Lambda; las pruebas locales funcionan con Python 3.10+.
- AWS SAM CLI y credenciales AWS configuradas para desplegar.
- Permisos para desplegar SAM y ejecutar Amazon Comprehend en la region elegida.

## Ejecutar el frontend

Desde `frontend/`:

```powershell
npm install
Copy-Item .env.example .env.local
```

Edita `frontend/.env.local` y asigna `NEXT_PUBLIC_API_URL` a la URL de API Gateway. Luego:

```powershell
npm run dev
```

Abre `http://localhost:3000` y carga `frontend/public/samples/demo-comments-es.csv`. La API debe estar desplegada y accesible desde el navegador.

## Desplegar la API con SAM

Desde `backend/`:

```powershell
sam build
sam deploy --guided
```

Configura el parametro `AllowedOrigin` con el origen del frontend (por ejemplo, `http://localhost:3000` durante desarrollo). Copia el valor de salida `AnalysisApiUrl` a `NEXT_PUBLIC_API_URL`. El endpoint del template es publico; revisa [costos y seguridad](docs/cost-and-security.md) antes de exponerlo.

## Pruebas y verificaciones

Desde `backend/`:

```powershell
python -m unittest discover -s tests -v
```

Desde `experiments/`:

```powershell
python -m unittest discover -s . -p "test_*.py" -v
```

Desde `frontend/`:

```powershell
npm run typecheck
npm run lint
npm run build
```

## Evaluacion comparativa

El experimento requiere un endpoint SageMaker ya desplegado y con contrato JSON. Consulta [experiments/README.md](experiments/README.md) para el formato, las metricas y la ejecucion. El MVP no crea ni administra endpoints SageMaker.

Mas informacion: [arquitectura](docs/architecture.md), [contrato API](docs/api-contract.md), [decisiones tecnicas](docs/technical-decisions.md).
