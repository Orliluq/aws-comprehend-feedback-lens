# Decisiones tecnicas

## Procesar el CSV en el navegador

El navegador valida el archivo y envia una lista JSON de comentarios. Esto evita una etapa de carga a S3 y evita persistir el archivo. El archivo queda sujeto a los limites de tamano del navegador, API Gateway y Lambda.

## Amazon Comprehend batch APIs

`BatchDetectSentiment` y `BatchDetectKeyPhrases` reducen el numero de llamadas al procesar muchos comentarios. La funcion limita los lotes a 25 y conserva el indice original al combinar las respuestas. Los errores parciales se reportan como fallo de solicitud; no se presentan resultados incompletos como un analisis exitoso.

## Un idioma por solicitud

Todos los comentarios de una solicitud usan el mismo codigo de idioma (`en`, `es` o `pt`). La interfaz solicita que se seleccione el idioma; la deteccion automatica queda fuera del MVP.

## Sin persistencia

Lambda no almacena los comentarios. El navegador recibe el resultado y permite exportarlo; no existe almacenamiento de resultados en el servidor.

## Experimento SageMaker separado

La API del MVP depende unicamente de Comprehend. El experimento acepta un endpoint SageMaker existente y un contrato de inferencia documentado, evitando acoplar la aplicacion al modelo o al contenedor del proyecto Community Pulse AI.
