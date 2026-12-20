# Ballesta pesada: preguntas abiertas (needs_review)

Fecha de consulta: 2026-12-20. Valores por defecto propuestos para la app entre paréntesis.

1. **Tope de apilado de mods** (needs_review). Fextralife dice que los mods se apilan; una búsqueda cita "hasta 3 del mismo tipo" (Kiranico, sin poder abrir la página) y un hilo de Steam habla de 4 escudos. Por defecto: limitar solo por el número de ranuras de la rareza (R1-2: 1, R3-4: 2, R5-8: 3, R9: 4, R10-12: 5).
2. **Nombres en español de los mods** (needs_review). No se encontró fuente oficial; los nombres de `name_es` son traducciones propias. Por defecto: mostrar el nombre en inglés entre paréntesis.
3. **Mod "Cañón largo" frente a "Largo alcance"**. La guía del usuario mezcla ambos. Por defecto: tratar "Largo alcance" como Long Range Up y "Cañón de poder" como Power Barrel.
4. **Special Scope (+30% a distancia supercrítica)** y mods Wyvernheart/Wyvernsnipe Tipo 2: una sola fuente (Fextralife). Por defecto: mostrarlos con aviso.
5. **Kushala Daora**: sin fuente que diga qué munición rebota con su barrera de viento en MHW. Por defecto: no marcar "prohibido", sugerir Balística y munición Explosiva.
6. **Racimo (Cluster) con Felino Bombardero**: las fuentes solo citan Adhesiva (Sticky), ballestas y lanza pistola. Por defecto: afirmar solo Sticky.
7. **Igni (evento Witcher)**: solo se confirma que quema raíces y que lo usa Geralt. Por defecto: retirar "aturdir" del texto.
8. **Rol de ballesta contra Behemoth Extremo**: sin fuente específica. Por defecto: marcar como sugerencia (Explosivos o Abanico), con Escudo para el salto y la explosión.
9. **Escudo pesado contra Fatalis**: sin fuente propia de ballesta pesada; solo hay una advertencia de daño de chip. Por defecto: conservar "evitar escudo pesado" como consejo.
10. **Elemental contra Alatreon**: la ballesta pesada tiene el multiplicador elemental más bajo (0,2) para derribarlo; sin comparación directa Perforante vs Elemental. Por defecto: elemental solo con apoyo del equipo.
11. **Zorah β+ y Artillería**: el catálogo local solo muestra Artillería en α+ (cabeza, torso y cintura). Las piezas β+ pueden no aportarla. Comprobar al montar el set A.
12. **Nombres Kjárr (Spark, Ice, Rage, Elemental)**: no verificados; solo se confirmó que existen ballestas Kjárr (p. ej., Scorchcannon). Por defecto: no usarlos como nombres de arma.
13. **"Tocado Dorado"**: se asume que es Yelmo luna dorada (Golden Lune, Rathian Dorada). Confirmar con el usuario.
14. **Despertar de Safi'jiiva**: habilidades de ballesta extraídas de resúmenes de Game8/GameWith, sin leer la página completa.
15. **Aumento de elemento/estado en ballesta pesada**: probablemente inútil porque el elemento viene de la munición. Por defecto: ocultarlo en el constructor.
16. **Contradicción interna de la guía**: el texto dice que la progresión excluye Safi'jiiva, Fatalis y Kjárr, pero el Excel usa Snipecannon/Burstcannon (de Safi) y "4 Fatalis" en varias filas. Por defecto: separar columnas "progresión" y "endgame".

<!-- build_seed.py: nuevas dudas -->

## Dudas nuevas al generar la semilla (build_seed.py)

17. **Pie de «pre-endgame»**. Las ballestas Safi, Kjárr, Taroth, Vor y de Alatreon se tratan como endgame; Demonlord Beastbuster (Rajang Furioso) y las de Lightbreak/Albadash/Chaos Wing también. La lista es única (`ENDGAME` en api/app/heavy_bowgun.py, leída por `Guns.END_RE`); Beastbuster ya no puede ir en pre-endgame (decisión de revisión).
18. **Sustituciones por clip 0**. Se elige la ballesta con más cargador entre las que tienen al menos el 90 % del ataque máximo; no se compara daño real (sin tabla de dps). Revisar las filas con `needs_review`.
19. **Piezas de armadura**. La hoja da nombres de set («Kaiser», «Shara β», «Kirin β»); las piezas concretas de los arquetipos B, C y E las eligió el script según las habilidades del catálogo. Falta que el usuario confirme que son las que quiere.
20. **Fatalis en el catálogo**. Las piezas de Fatalis aparecen como set «Dragon α+/β+» (bonus Fatalis Legend) sin nombre en español; Fatalis tampoco tiene `name_es`.
21. **Esquema de guías**. `research/schemas/guides.schema.json` no admite `kind: "weapon"` y el cargador de investigación no conoce el tema `heavy_bowgun` ni salta `corrections.json`. Hay que ampliar el esquema y `load_research.py` (fuera del alcance de este script).
22. **Artillería 5 en el arquetipo A**. Con 3 piezas de Zorah α+ (cabeza 2, torso 2, cintura 1) se llega al 5 pero solo con el bonus de set; el set de Fatalis del endgame no trae Artillería, así que la hoja («4 Fatalis + Kulve α+») pierde el 5 para Explosivos.
23. **Mira especial / mods Tipo 2**. El id `special` del contrato agrupa los dos mods de disparo especial (Wyvernheart y Wyvernsnipe); `scope` es la mira especial.
26. **Retroceso -1 y desviación 0-4 (weapon_ammo.csv)**. MHWorldData usa `recoil = -1` en algunas celdas de munición y un valor de desviación 0-4 por ballesta sin explicarlo. La UI muestra -1 como «—» y la desviación como un nivel; no hay fuente que confirme que -1 significa «sin retroceso/no aplica» ni cómo se traducen 0-4 a las desviaciones del juego (ninguna, baja, media, alta...). needs_review.
24. **Retroceso en la tabla**. Se asume que un número mayor es más retroceso; no hay una fuente que lo diga con claridad.
25. **Kulve Taroth, Rayo en fase manto**: no se pudo verificar la mecánica de la hoja; se deja como dato de la hoja con `needs_review`.
27. **Variantes de endgame de Chancla de Fresa (vídeo ZJUWbVLNR9A)**. Verificado con Game8/Fextralife: los nombres de las habilidades despertadas de las ballestas de Safi'jiiva (Aumento de ataque I a V, Mejora de ranuras I a IV, Capacidad de Normal/Perforante/Abanico/Elemental I a III, Supresor de retroceso, Supresor de desvío, Asistencia de recarga); no existe Capacidad de Explosivo. Sus nombres en español no están en el catálogo y se dan con el inglés entre paréntesis.
28. **Cañón de poder y Perforante**. La wiki dice que sube la frecuencia de impactos («tick rate») de la munición Perforante; el vídeo lo describe como más recorrido del proyectil. Se muestra la versión de la wiki. Sin confirmar si el alcance cambia.
29. **Artillería y enfriamiento del disparo especial**. Chancla de Fresa afirma que acorta el enfriamiento de Corazón y Francotirador de Wyvern. La wiki solo lo documenta para el Fuego de Wyvern de la lanza pistola y un hilo de GameFAQs dice que Artillería no afecta a las explosiones de Francotirador. Sin confirmar; está marcado `needs_review`.
30. **Capa de impacto y Explosivo**. La wiki confirma ×1,3 de aturdimiento en ataques que ya aturden y un añadido a los demás; no se ha comprobado que valga para la munición de ballesta. El nombre «Capa de impacto» no está en el catálogo (sin confirmar en el juego).
31. **Explosivo sin distancia crítica**. Confirmado por Game8 y Fextralife (daño fijo que no depende de la distancia). El vídeo no da un objetivo concreto para la variante Explosiva; `target_es` queda vacío.
32. **Equipo del vídeo**. El vídeo no dice si las piezas de Brach Colérico y Rajang Rabioso son α+ o β+, ni da niveles de habilidad; las variantes no indican niveles. La «armadura de evento» de la build Explosiva no tiene nombre en el vídeo.
