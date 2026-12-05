# Contrato de la API

## `POST /analyze`

`Content-Type: application/json`

```json
{
  "languageCode": "es",
  "comments": [
    { "id": "1", "text": "El servicio fue excelente." },
    { "text": "La atencion fue terrible." }
  ]
}
```

`languageCode` debe ser `en`, `es` o `pt`. `comments` debe contener entre 1 y 250 objetos. `id` es opcional, debe ser texto de hasta 128 caracteres y se devuelve sin cambios. `text` debe ser texto no vacio de hasta 5.000 bytes UTF-8.

## Respuesta `200`

```json
{
  "results": [
    {
      "id": "1",
      "text": "El servicio fue excelente.",
      "sentiment": "POSITIVE",
      "sentimentScore": {
        "Positive": 0.98,
        "Negative": 0.01,
        "Neutral": 0.01,
        "Mixed": 0.0
      },
      "keyPhrases": ["servicio"]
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
```

`sentiment` es `POSITIVE`, `NEGATIVE`, `NEUTRAL` o `MIXED`. Los scores son las probabilidades entregadas por Comprehend. Las puntuaciones de este ejemplo son ilustrativas.

## Errores

Los errores devuelven JSON con `{ "error": "..." }`.

- `400`: JSON invalido, campos incorrectos, idioma no soportado o texto fuera de limites.
- `413`: mas de 250 comentarios.
- `502`: Comprehend no pudo procesar todos los documentos o rechazo la operacion.
- `503`: throttling o indisponibilidad temporal de Comprehend.
- `500`: error interno no esperado.

La respuesta permite CORS para el origen configurado en el despliegue. El origen predeterminado del template (`*`) es practico para pruebas y debe reemplazarse por el origen exacto del frontend en entornos publicados.
