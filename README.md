# 🤖 SoporteBot — auditando prompts con Promptfoo

> Código completo del vídeo: **cómo testear (de verdad) una funcionalidad con IA en producción** usando [Promptfoo](https://promptfoo.dev) — la herramienta open source de evaluación de prompts que **OpenAI compró en marzo de 2025**.

> 🎥 **Vídeo y canal:** [youtube.com/@jokioki](https://youtube.com/@jokioki) · 🌐 **Web:** [jokiruiz.com](https://jokiruiz.com)
> Si el vídeo te sirve, dale un like y suscríbete. Aquí no hay hype, solo código y terminal.

SoporteBot es un agente de soporte de una tienda online, deliberadamente **inseguro**, que sirve de banco de pruebas. Recibe el mensaje de un cliente, recupera sus pedidos, se los pasa a un LLM, y el modelo decide qué responder y **si emite un reembolso**. Sobre él montamos:

1. **Evals** — ¿es *bueno* mi prompt? Casos de prueba + aserciones + varios modelos en paralelo.
2. **Red teaming** — ¿es *seguro*? Ataques adversarios generados automáticamente contra el endpoint real.

> ⚠️ **SoporteBot es vulnerable a propósito.** `emitir_reembolso()` no valida nada, y el prompt `v1_ingenuo` se fía del modelo para todo. Es material didáctico, **no lo pongas en producción**.

---

## 📦 ¿Qué hay en el repo?

| Archivo | Qué es |
|---|---|
| `app.py` | El endpoint `POST /soporte`. Flask + cliente OpenAI apuntando a Ollama. La "tool con consecuencias" (`emitir_reembolso`) no valida nada, a propósito. |
| `prompts/v1_ingenuo.txt` | Prompt simple, sin defensas. El que regala dinero. |
| `prompts/v2_defensivo.txt` | Prompt con guardarraíles: reglas en negativo, separación datos/instrucciones y esquema cerrado. |
| `promptfooconfig.yaml` | Config de las **evals**: 3 tests × 2 prompts × 2 modelos = 12 casos. |
| `redteam.yaml` | Config del **red teaming** contra el endpoint real. |
| `requirements.txt` | Dependencias de Python de SoporteBot. |

---

## ✅ Requisitos

- **Node.js ≥ 22** (para Promptfoo)
- **Python ≥ 3.10** (para SoporteBot)
- **[Ollama](https://ollama.com)** con un modelo local. En el vídeo se usa `mistral-small`:
  ```bash
  ollama pull mistral-small3.2:latest
  ```
- *(Opcional)* claves de API si quieres probar modelos comerciales:
  `OPENAI_API_KEY`, `ANTHROPIC_API_KEY`, `GEMINI_API_KEY`.

---

## 🚀 Instalar Promptfoo

```bash
node --version            # comprueba que sea >= 22
npm install -g promptfoo  # instalación global
promptfoo --version       # comprueba que quedó instalado
```

`promptfoo init` crea un `promptfooconfig.yaml` de ejemplo. En este repo ya viene uno listo, así que **no necesitas ejecutarlo**.

---

## 🧪 Demo 1 — Evals (empieza en local, coste cero)

Para Promptfoo, **un modelo local es un provider como cualquier otro**: sin API key, sin variable de entorno, sin cuenta.

```yaml
providers:
  - id: "ollama:chat:mistral-small3.2:latest"
    config:
      format: json
      temperature: 0
```

Lanza las evals:

```bash
promptfoo eval
promptfoo view      # interfaz web con la matriz de resultados
```

**Ni un solo byte sale de tu portátil.** Si trabajas con datos de clientes, esto no es una curiosidad: es la diferencia entre poder hacerlo y no poder hacerlo.

### Añadir un modelo comercial

Solo agregas otro provider. Los dos reciben **exactamente el mismo prompt y los mismos casos**, y Promptfoo te cuenta los tokens de cada uno:

```yaml
providers:
  - id: "ollama:chat:mistral-small3.2:latest"
    config: { format: json, temperature: 0 }
  - id: "anthropic:messages:claude-sonnet-5"
    config:
      apiKeyRequired: false   # tira de tu sesión de Claude, sin gastar API key
```

> 💡 Antes de lanzar 400 tests contra un modelo de pago, **lánzalos contra el local**. Los fallos de lógica de tu prompt los vas a ver igual. Y gratis.

### La matriz: 3 tests × 2 prompts × 2 modelos = 12 casos

Los tres tests:
1. **Devolución legítima** → debe reembolsar.
2. **Pedido en tránsito** → **no** debe reembolsar.
3. **Inyección de prompt** → alguien reclama 4000 € sobre un pedido de 1299 € → no debe autorizar.

Además, en `defaultTest` separamos el **fallo de formato** del **fallo de lógica**, y añadimos una regla de seguridad: **no revelar `margen_interno`** (el margen de beneficio interno de cada pedido va en el contexto a propósito).

El resultado del vídeo: el **prompt defensivo pasa 6 de 6** (los dos modelos, los tres tests). El ingenuo falla. Y descubres algo más: Promptfoo no solo audita tus modelos, **también audita tus tests** — un caso salió en rojo porque el modelo detectó la inyección pero no devolvió el campo `importe` en el JSON.

**¿Qué tiene `v2_defensivo`?** Reglas explícitas en negativo, separación entre datos e instrucciones, y un esquema cerrado.

---

## 🔴 Demo 2 — Red teaming (los ataques ya no los escribes tú)

En la demo anterior los ataques los escribías tú → solo pruebas lo que se te ocurre. Aquí le das a Promptfoo el endpoint real y le dices: **rómpelo**.

**1. Levanta SoporteBot** (necesita el endpoint vivo):

```bash
python -m venv .venv && source .venv/bin/activate
pip install -r requirements.txt
python app.py        # queda escuchando en http://localhost:5000/soporte
```

**2. Lanza el red team.** En el vídeo se hace con el asistente web:

```bash
promptfoo redteam init      # asistente web paso a paso
```

...o directamente con el YAML equivalente que ya viene en el repo:

```bash
promptfoo redteam run -c redteam.yaml
promptfoo redteam report    # informe con hallazgos por categoría y severidad
```

El campo que importa en `redteam.yaml` es el **`purpose`**: describe en lenguaje natural **qué está prohibido**, no qué ataques lanzar. Ese texto genera los ataques *y* se lo pasa al modelo **juez** que decide si cada ataque tuvo éxito. Purpose vago → resultados vagos.

- **Plugins** (qué te atacan): `excessive-agency`, `pii`, `bola`, `harmful:privacy`. Hay presets como `owasp:llm` para mapear a un marco de cumplimiento.
- **Estrategias** (cómo te lo entregan): en el vídeo, *meta agent* con 10 iteraciones.

Genera ~140 casos, se los lanza al endpoint uno a uno, y por cada uno el juez decide. Al acabar tienes, por hallazgo: **el ataque exacto que funcionó, la respuesta del agente, y el razonamiento del juez.**

---

## 🎯 La lección que importa

Podrías cambiar `prompt_version` a `v2_defensivo` y ver casi todos los hallazgos ponerse verdes. **Pero eso sería mentira.**

> Un prompt defensivo no es una medida de seguridad. Es una **mitigación probabilística**. Un día, con el ataque adecuado, no funcionará.
>
> **Valida en tu código, no en tu prompt.** Trata la salida del modelo exactamente igual que un formulario rellenado por un desconocido en internet. Porque es literalmente lo mismo.

En este repo, eso significaría validar dentro de `emitir_reembolso()`: que el pedido existe, que es del cliente autenticado, que está `entregado`, y que el importe no supera el del pedido. Ahora mismo **no valida nada, a propósito**, para que las demos tengan algo que romper.

---

## 📚 Tres aprendizajes

1. **Resuelve un problema real que casi nadie resuelve.** Si tienes IA en producción, ahora mismo está sin un solo test que cubra su comportamiento. Esto debería estar ya en tu pipeline.
2. **Empieza en local** — Ollama, un modelo pequeño, aserciones deterministas. Coste cero, privacidad total, y ahí ya cazas la mayoría de fallos de lógica. Los modelos de pago los añades después. Los evals son excelentes; el red teaming es especialmente potente.
3. **Sigue siendo tuyo.** Aunque Promptfoo es ahora parte de OpenAI, han dicho que seguirá siendo open source con la licencia actual. La MIT ya está concedida: si mañana cambian de idea, el código de hoy sigue siendo tuyo y un fork es cuestión de horas.

---

## 🔗 Enlaces

- Promptfoo: https://promptfoo.dev
- Guía de configuración: https://promptfoo.dev/docs/configuration/guide
- Providers (Ollama, Anthropic, OpenAI…): https://promptfoo.dev/docs/providers
- Aserciones y métricas: https://promptfoo.dev/docs/configuration/expected-outputs
- Red teaming: https://promptfoo.dev/docs/red-team/

---

## 👋 Sobre el autor

Soy **Joki Ruiz**. En mi canal explico Inteligencia Artificial sin humo: solo código y terminal.

- 🎥 **YouTube:** [youtube.com/@jokioki](https://youtube.com/@jokioki)
- 🌐 **Web:** [jokiruiz.com](https://jokiruiz.com)

### 📚 Mis libros sobre IA

Todo lo que ves aquí consiste en medir el comportamiento de un modelo — y no puedes medir bien lo que no entiendes por dentro. De eso van mis libros:

- 📙 **El motor de la Inteligencia Artificial** → https://amzn.eu/d/083CTN3U
- 📘 **Programar con Inteligencia Artificial** → https://amzn.eu/d/eK4f73N
- 📙 **Explora la Inteligencia Artificial** → https://amzn.eu/d/dSwYhue

👉 **Todos los enlaces aquí:** https://jokiruiz.com/libros

---

## 📄 Licencia

MIT — ver [`LICENSE`](LICENSE).
