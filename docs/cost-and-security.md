# Costos y seguridad

## Datos y privacidad

- El CSV se lee localmente en el navegador y no se sube a S3.
- Los comentarios se envian por HTTPS a API Gateway y de alli a Lambda y Amazon Comprehend para su analisis.
- La aplicacion no persiste comentarios ni resultados en una base de datos.
- No registres cuerpos HTTP, textos, credenciales ni respuestas completas del servicio. Revisa las politicas de retencion y acceso a logs del entorno.
- El usuario debe tener autorizacion para enviar el contenido a AWS y considerar las politicas de privacidad y residencia de datos aplicables.

## Permisos

La funcion recibe un rol de ejecucion con acceso solo a `comprehend:BatchDetectSentiment` y `comprehend:BatchDetectKeyPhrases`. Las llamadas necesitan `Resource: "*"` porque las operaciones batch no admiten un recurso IAM especifico.

## Exposicion de la API

El endpoint del template no requiere autenticacion y, por tanto, es publico. El throttling de API Gateway reduce abusos accidentales, pero no sustituye autenticacion, cuotas de uso ni proteccion contra costos inesperados. Antes de publicar el frontend:

1. Configura `AllowedOrigin` con el origen real del sitio, no `*`.
2. Agrega autenticacion y autorizacion adecuadas al producto (por ejemplo, un authorizer de Cognito).
3. Configura alarmas de costos, monitoreo y limites de concurrencia/cuotas.
4. Verifica que los logs no capturen cuerpos de solicitudes.

No pongas credenciales AWS ni claves privadas en variables `NEXT_PUBLIC_*`; estas se distribuyen al navegador.

## Costos

Comprehend cobra por volumen de texto y los precios dependen del servicio, region y fecha. Lambda y API Gateway tambien pueden generar costos. SageMaker puede cobrar por el tiempo que un endpoint permanece provisionado, incluso sin inferencias. Consulta el pricing vigente y crea presupuestos/alertas antes de una prueba publica.

El estimador de `experiments/evaluate.py` usa precios proporcionados por el usuario; no contiene una tarifa oficial ni sustituye una factura o calculadora de AWS.
