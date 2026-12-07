> Exportaciones históricas. Los modelos activos se cargan desde `server/`.

# Modelos de inferencia

CNN actual: `real-o-ia-shutterstock-cnn.zip`, proporcionado por el usuario. Entrada RGB de 128 × 128, REAL=0 / FAKE=1, umbral 0.5.

- `cnn/model.json` y `cnn/group1-shard1of1.bin`: arquitectura y pesos de TensorFlow.js.
- `metrics.json`: métricas Shutterstock v4, accuracy 0.9952476238119059.
- `parity.json`: entrada de 128 × 128 y puntaje de referencia de Colab.

K-means original de CIFAKE, conservado independientemente:

- `kmeans.json`: escalador, centroides y asociación de grupos; entrada 32 × 32.
- `kmeans-metrics.json`: métricas y protocolo originales de CIFAKE.
- `kmeans-parity.json`: caso original de características y distancias.

Ejecutar `pnpm verify:models` para comprobar ambas referencias. Los ZIP originales no son necesarios para servir la aplicación. El notebook incluido en el repositorio corresponde a CIFAKE, no a esta nueva CNN Shutterstock.
