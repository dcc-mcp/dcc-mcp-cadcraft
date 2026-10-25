"""Independent bounded 2D CADCraft adapter."""

__version__ = "0.1.0.dev0"


def __getattr__(name):
    if name == "CadCraftMcpServer":
        from .server import CadCraftMcpServer

        return CadCraftMcpServer
    if name in {"NativeSession", "SessionConfig"}:
        from .native import NativeSession, SessionConfig

        return {"NativeSession": NativeSession, "SessionConfig": SessionConfig}[name]
    raise AttributeError(name)
