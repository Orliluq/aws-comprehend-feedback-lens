# Arquitectura

## Componentes

- **Frontend:** Next.js y TypeScript. Lee el CSV en el navegador, valida su estructura y envia comentarios en JSON. Renderiza resumen, distribucion, frases clave, filtros y descargas.
- **API:** Amazon API Gateway HTTP API publica `POST /analyze`, configura CORS y limita el ritmo de peticiones.
- **Procesamiento:** AWS Lambda valida la solicitud, separa comentarios en lotes de hasta 25 y llama a las APIs batch de Amazon Comprehend.
- **Analisis:** Amazon Comprehend devuelve sentimiento y frases clave para ingles (`en`), espanol (`es`) o portugues (`pt`).
- **Persistencia:** No hay base de datos ni carga a S3. La Lambda devuelve los resultados directamente al navegador.
- **Experimentos:** `experiments/` evalua Comprehend frente a un endpoint SageMaker independiente; no forma parte del flujo del MVP.

## Flujo de datos

```text
CSV local -> validacion en el navegador -> HTTPS POST /analyze
          -> API Gateway -> Lambda -> BatchDetectSentiment
                                      -> BatchDetectKeyPhrases
          <- JSON con resultados y resumen <- Lambda <- Comprehend
```

El navegador mantiene los resultados durante la sesion y puede descargarlos como CSV o JSON. Los resultados desaparecen al cerrar o recargar la pagina.

## Limites de procesamiento

- Maximo de 250 comentarios por solicitud.
- Maximo de 5.000 bytes UTF-8 por comentario.
- Amazon Comprehend procesa como maximo 25 documentos por llamada batch.
- El MVP limita el archivo CSV a 2 MB.
- Cada solicitud usa un solo idioma; no se detecta automaticamente.

Los limites de texto de la API de Comprehend pueden cambiar. Confirma los limites vigentes en la region elegida antes de aumentar los valores.
