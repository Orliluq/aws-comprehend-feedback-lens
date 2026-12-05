# Comparacion de modelos

Este experimento compara Amazon Comprehend con el endpoint de SageMaker usado en Community Pulse AI. Ejecuta las mismas frases etiquetadas contra ambos modelos y calcula accuracy, precision, recall, F1, latencia media y matriz de confusion.

## Dataset

`dataset/labeled_comments.csv` contiene ejemplos pequenos escritos para demostrar el flujo. Las etiquetas son ilustrativas y no sustituyen un conjunto evaluado por anotadores. Antes de tomar decisiones de modelo, amplia el dataset, documenta las reglas de anotacion y revisa los desacuerdos entre anotadores.

Columnas requeridas:

- `text`: comentario a clasificar.
- `expected`: una de `POSITIVE`, `NEGATIVE`, `NEUTRAL` o `MIXED`.
- `language`: `en`, `es` o `pt`.
- `id`: identificador opcional para seguimiento local.

## Contrato del endpoint SageMaker

El evaluador envia una invocacion por fila a un endpoint ya desplegado:

```json
{"text": "The support team was helpful.", "languageCode": "en"}
```

El endpoint debe devolver JSON con el sentimiento:

```json
{"sentiment": "POSITIVE"}
```

Adapta el formato de solicitud/respuesta en `evaluate.py` si el contenedor existente usa otro contrato. El evaluador no crea, modifica ni elimina endpoints.

## Ejecucion

Configura las credenciales de AWS mediante el proveedor estandar de Boto3 y selecciona una region con acceso a Comprehend y al endpoint. Luego ejecuta desde la raiz del repositorio:

```powershell
python experiments/evaluate.py --sagemaker-endpoint community-pulse-sentiment --region us-east-1
```

Para estimar costos, proporciona los precios vigentes de tu region y la ventana realmente facturada del endpoint:

```powershell
python experiments/evaluate.py `
  --sagemaker-endpoint community-pulse-sentiment `
  --region us-east-1 `
  --comprehend-usd-per-unit 0.0001 `
  --sagemaker-usd-per-hour 0.12 `
  --sagemaker-billed-hours 1
```

El costo de Comprehend usa unidades estimadas de 100 caracteres con el minimo facturable documentado por solicitud; verifica el precio regional vigente antes de usarlo. SageMaker factura el endpoint provisionado mientras esta activo, no solo el tiempo de inferencia. `--sagemaker-billed-hours` debe reflejar esa ventana; no interpretes la latencia del script como costo de infraestructura.

No se codifican precios, nombres de endpoint ni credenciales. Las latencias incluyen el tiempo de red y de respuesta observado desde el proceso local.

Pruebas de metricas:

```powershell
python -m unittest discover -s experiments -p "test_*.py" -v
```
