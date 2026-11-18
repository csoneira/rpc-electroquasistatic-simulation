# Electromechanical coupling discussion — 2026-10-19

## Context and purpose

This note preserves a discussion from **19 October 2026** between Caye and Alberto Suárez about the next stage of the MRPC spacer-field simulation: coupling the already validated electrical/EQS model to mechanical deformation of the detector.

The repository currently contains a one-way electromechanical post-processing stage: the electrical solution produces Maxwell stress / pressure and a resulting deflection estimate, but that displacement does **not** modify the gap, mesh, capacitance, field, or subsequent electrical solution. This conversation records possible routes for moving from that one-way check toward a genuinely coupled electromechanical equilibrium.

The main ideas raised for future work are:

1. First quantify the static, uncoupled deflection and perform a mesh-independence study before attempting a moving mesh.
2. Avoid remeshing if possible, for example by keeping a fixed mesh and relabelling elements/material regions as the geometry changes.
3. Consider a weakly coupled fixed-point/Picard iteration in which deformation changes the local gap, the gap changes the electric field and electrostatic pressure, and the updated pressure changes the deformation, iterating until the displacement converges.

The transcript below is reproduced **verbatim** from the text supplied for
archival purposes. The image blobs originally committed with the conversation
were not valid decodable images, so the figures embedded after the messages at
16:58 and 17:03 are explicitly labeled reconstructions based only on the text.

## Verbatim transcript

```text
[19/10, 16:01] Caye: Buenas Alberto, sobre lo que estuvimos hablando el otro día de mi problema con el campo eléctrico en el detector plano paralelo, hoy lo enseñé a mi supervisor y le pareció muy interesante, y con posibilidad de darle más vidilla y continuidad. Lo digo más que nada para que sepas que está el asunto candente, no parado, y que quizá en un futuro muy cercano vuelva a acudir a ti
[19/10, 16:10] Caye: Te puedo dar un pequeño teaser de cómo está la cosa, que en resumidas cuentas es:

El simulador se compone de tres etapas:
1. la física de las avalanchas electrónicas (ns timescale), i.e. cómo se acumulan para generar una corriente (I_dep) que entrará en la siguietne etapa. Esto es muy físico y puede ser muy bonito, pero es estrictamente "otro mundo" en lo que respecta al problema en la escala temporal de milisegundos.
2. La resolución de Maxwell EQS en los términos que hablamos el otro día para, dado un estado del potencial, determinar su evolución.
3. Dado el potencial solución, calcular la tensión en cada punto y, si cabe, calcular el desplazamiento. Aquí está ahora mismo lo interesante: hacer una malla que se desplace no es cosa para nada trivial, como sabes. Ahora mismo en mi simulador esta tercera etapa está solo entrando como "check", pero NO tiene impacto en la malla. Es solo informativo. En el futuro querría que la malla se "mueva" y este campo se recalcule con las nuevas posiciones, simulando el problema electromecánico algo más completo. Mi objetivo, idealmente, sería ser capaz de determinar el desplazamiento dado por una diferencia de presiones externa e interna y la fuerza ejercida por el propio campo, y de ahí determinar el estado final del detector en el equilibrio, ya "torcido", digamos.
Los pasos 1 y, especialmente, 2, han sido validados con datos experimentales. El siguiente paso sería tratar de acoplar el paso 3. ¿Ideas, algo que te sugiera el problema, inspiraciones, familiaridades? Muchas gracias!!
[19/10, 16:51] Alberto Suárez: Bueno, primero de todo, enhorabuena, que ya haber efectuado y validado esos dos primeros pasos es un gran avance. Sobre el tercero, observaciones al vuelo:

1) Me fijaría en qué valor de deflexión te da el cálculo para una malla fija. Esto es resolver el problema estático desacoplado: el EM genera una fuerza y se transforma en un desplazamiento de la estructura, y ahí nos quedamos. Esto es útil por varios motivos: si resulta que has hecho una malla donde cada cubito tiene un espesor de X, y encuentras que el desplazamiento estático es muchísimo menor que X, tu malla no es capaz de captar efectos finos, así que por mucho que la hagas móvil, es posible que te estés comiendo el fenómeno. Deberías probar con varias mallas estáticas y ver si hay o no independencia de malla, y refinarla hasta que la haya, idealmente, o hasta que llegues a una finura que te sea incompatible con tus recursos de cálculo. Más elementos, más tiempo de cálculo, pero si me sobran recursos o puedo paralelizar y no tengo independencia de malla, pues sigamos refinando. Además, ver el desplazamiento que te sale te puede dar una idea mejor del fenómeno, ver si te cuadra con lo que esperarías y hasta condicionar los pasos siguientes.

2) Las mallas móviles son un coñazo. Siempre que se pueda, hay que evitarlas. A veces, hay formas de lograrlo. Por ejemplo, si tienes unos imanes "orbitando" alrededor de un cilindro, puedes mallar todo de forma muy estructurada, tanto imanes como aire, y simular el movimiento reetiquetando elementos de la malla fija: en tiempo cero, a ti te toca ser aire, en tiempo uno ya perteneces al imán, en tiempo dos ya ha pasado y vuelves a ser aire. Con esto intento decir que, a veces, hay estratagemas para evitar el remallado. Quizás, esta táctica del reetiquetado de elemento pudiese serte útil, no lo sé, pero requiere una malla finita para adaptarse bien a la pieza que se te curve. En tu caso, puedes decirle a los elementos si en tiempo 0 son vidrio o gas y cambiar el etiquetado de forma inteligente en cada iteración.

3) En la línea anterior, se me ocurre otra estrategia alternativa. Cuando resolví un problema de magnetostática consistente en el campo actuando sobre un ferromagnético, la permeabilidad de este depende del campo que vea. Pero el propio ferromagnético reconduce y concentra las líneas de campo que salen de la solución en vacío de las bobinas helmholtz que generaban B. La solución fue realizar una iteración de picard: calculo B en vacío -> con el campo B calculo mu -> con el nuevo mu recalculo B en todo el espacio  -> con B recalculo mu --> ....->  |B_n+1 -B| < eps y satisfago el test de parada: ya tengo el B y el mu que corresponden. En tu caso, se me ocurre algo así para evitarte la malla móvil. Si efectivamente estamos en un análogo a condensadores de placas plano-paralelas, podemos decir que el campo sale perpendicular (salvo en los bordes) de una placa a otra, siendo aproximadamente E = V/d, donde d es el gap. Pero si has calculado la deformación w(x), podemos decir que d(x) = d0 - w(x), es decir, el gap inicial se habrá reducido según ese perfil de deformación. Y teniendo ese nuevo E, lo enchufas en la expresión de p, y con p calculas una nueva w, y con la w recalculas d, y con eso un nuevo E, y ciclas hasta que se satisfaga un test de parada |w_k+1 - w_k| < eps. Esto es lo que llaman un weak-coupling: aproximo mi efecto (condensador, desprecio efectos de borde) y resuelvo en ciclo, pero me ahorro las molestias de la malla nueva.

A ver si alguna de las estrategias te puede servir, antes de tirar a la malla móvil
[19/10, 16:58] Alberto Suárez: A una cosa así me refiero en el tema del reetiquetado. Este es el problema que le tutoricé a este chiquillo del que he hablado alguna vez. Tienes un tambor con algunos imanes incrustados (visto de frente, uno de cada dos elementos es un imán y el otro es el aire entre ellos). El tambor rota sobre una chapa de metal curvado. Pues en cada paso, haces que, según la velocidad angular del tambor, cada elemento sea o aire o imán. Así, solo mallas una vez. Esto que muestro es solo la idea de la malla, la de verdad es mucho más fina (cada imán son muchos elementos), pero la clave es esto que cuento y ahorra muchos recursos y esfuerzo
```

![Reconstructed schematic based on the 16:58 message: fixed-mesh element relabelling for a rotating magnet/air geometry](./assets/electromechanical_coupling_2026-10-19/element_relabeling_rotating_magnets_reconstruction.png)

```text
[19/10, 17:03] Alberto Suárez: Y esto es una iteración del método para magnetostática del que te hablaba. Pues algo así puedes plantear también con lo que te puse arriba
```

![Reconstructed schematic based on the 17:03 message: Picard iteration in the magnetostatic solver](./assets/electromechanical_coupling_2026-10-19/picard_iteration_magnetostatics_reconstruction.png)

## Future continuation point

When this topic is resumed, the natural starting point is to compare the characteristic mechanical deflection scale against the electrical mesh spacing, establish static mesh convergence, and then decide whether the next implementation should be a weak fixed-point coupling on a fixed geometry or a geometry-updating/moving-mesh formulation.
