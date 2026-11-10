# Socket-dependent validation report

Date: 10 November 2026  
Environment: Windows 11 workspace, CPython 3.13.7 (MSC v.1944 AMD64), Windows Proactor event-loop policy.

## Reproduction and evidence

The smallest reproducer was `socket.socketpair()` in a fresh Python process. A `faulthandler` dump after three seconds showed the main thread blocked in:

```text
socket.py:295 in accept
socket.py:627 in _fallback_socketpair
<reproducer> in <module>
```

The operation did not raise from `socket.socketpair()`; it remained blocked until the execution session was interrupted. A bounded lower-level loopback probe then separated socket setup from connection permission: binding and listening on `127.0.0.1` succeeded, while `client.connect(listener.getsockname())` immediately raised:

```text
PermissionError: [WinError 10013] An attempt was made to access a socket in a way forbidden by its access permissions
```

The exact affected operation is loopback TCP connect, which Python 3.13's Windows fallback needs in order to implement `socket.socketpair()` on this runtime.

The same stack appears through the application-facing callers:

| Probe | Observed outcome |
| --- | --- |
| Import `pathgraph_ai.api.service`, call `create_app()` | Completed without starting the lifespan or opening a socket |
| Load `CompetencyGraph`, `LexicalResolver`, `PathEngine`, and `SkillExtractor` directly | Completed; graph load and resolver initialization were measured independently |
| `TestClient.__enter__()` | Blocked while asyncio created a Proactor event loop's self-pipe, before FastAPI lifespan startup |
| `lab.app.create_app()` | Blocked inside Gradio `Blocks.queue()` → `safe_get_lock()` → `asyncio.Runner` event-loop creation, before UI config construction |
| `socket.socketpair()` directly | Blocked at `_fallback_socketpair()` → `accept()`; no exception returned |
| Bounded loopback TCP probe | `bind()` and `listen()` succeeded; `connect()` raised WinError 10013 |
| `python -m pip check` | No broken requirements reported |

Installed versions were FastAPI 0.158.2, Starlette 1.9.0, HTTPX 0.28.1, Uvicorn 0.54.0, Gradio 6.31.0, pytest 9.1.1, and Python 3.13.7. No application exception or dependency incompatibility was observed before the blocked socket primitive.

## Diagnosis

The confirmed failure is an execution-environment restriction denying loopback TCP connections (WinError 10013). It is not evidence of an application route, lifespan, or Gradio event-wiring defect. The stack fails before those application behaviors execute. Python's socket-pair fallback then remains blocked at `accept()` instead of propagating the connect denial; use an external process timeout when reproducing this specific environment behavior.

Actual FastAPI and Gradio listener startup has not been verified in this Windows workspace. No security policy was changed and no socket workaround or global mock was added.

## Supported verification path

`scripts/smoke_services.py` starts the real FastAPI and Gradio processes on ephemeral loopback ports, checks health, extraction and recommendations, then fetches the Gradio config and verifies registered workspaces and handlers. It has bounded readiness and shutdown. It is intended for a runner that permits localhost sockets.

`ci.workflow.yml` defines an Ubuntu GitHub Actions workflow that builds the actual ESCO data, runs unit/graph, endpoint, and lab suites, runs the localhost process smoke tests, then builds and starts the production Docker image for HTTP health and recommendation checks. It contains no deployment step or secrets. It is currently a staged workflow definition inside `ai/`; this workspace only grants write access to `ai/`, while GitHub requires the workflow at the repository-level `.github/workflows/ci.yml`. It cannot be installed or executed from this workspace without changing the filesystem access boundary.

## Validation status

Previously completed before this task: 406 unit/graph tests, 9 selected integration tests, and 17 lab pipeline/graph tests passed. During this task, dependency health and the non-socket import/data initialization probes were repeated. The new process smoke and Docker checks are pending execution on GitHub Actions or another socket-enabled Docker host. No CI result is claimed from the presence of the workflow definition.
