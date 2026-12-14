"""Global Core router: one unified engine per subject, lazy engine construction."""
from __future__ import annotations
from threading import RLock
from functools import lru_cache
from typing import Any, Callable

_ENGINE_FACTORIES: dict[str, Callable[[], Any]] = {
    "biology": lambda: __import__("src.engines.biology_engine",fromlist=["create_engine"]).create_engine(),
    "geography": lambda: __import__("src.engines.geography_engine",fromlist=["create_engine"]).create_engine(),
    "chemistry": lambda: __import__("src.engines.chemistry_engine",fromlist=["create_engine"]).create_engine(),
    "physics": lambda: __import__("src.engines.physics_engine",fromlist=["create_engine"]).create_engine(),
    "mathematics": lambda: __import__("src.engines.mathematics_engine",fromlist=["create_engine"]).create_engine(),
    "ict": lambda: __import__("src.engines.ict_engine",fromlist=["create_engine"]).create_engine(),
    "statistics": lambda: __import__("src.engines.statistics_engine",fromlist=["create_engine"]).create_engine(),
    "economics": lambda: __import__("src.engines.economics_engine",fromlist=["create_engine"]).create_engine(),
    "bangla": lambda: __import__("src.engines.bangla_engine",fromlist=["create_engine"]).create_engine(),
    "english": lambda: __import__("src.engines.english_engine",fromlist=["create_engine"]).create_engine(),
    "electronics": lambda: __import__("src.engines.electronics_engine",fromlist=["create_engine"]).create_engine(),
    "astronomy": lambda: __import__("src.engines.astronomy_engine",fromlist=["create_engine"]).create_engine(),
    "music": lambda: __import__("src.engines.music_engine",fromlist=["create_engine"]).create_engine(),
    "multilingual": lambda: __import__("src.engines.multilingual_engine",fromlist=["create_engine"]).create_engine(),
}
_ALIASES={"math":"mathematics","geo":"geography","computer science":"ict","computer/ict":"ict","bengali":"bangla","song":"music","electronic":"electronics"}
class GlobalCore:
    """Routes explicit subject requests; does not guess a subject from a query."""
    def __init__(self):
        self._instances:dict[str,Any]={}
        self._lock=RLock()
    @property
    def subjects(self)->tuple[str,...]:
        return tuple(sorted(_ENGINE_FACTORIES))
    def route(self,subject:str,capability:str,payload:dict[str,Any])->dict[str,Any]:
        key=str(subject or "").strip().lower()
        key=_ALIASES.get(key,key)
        if key not in _ENGINE_FACTORIES:
            return {"ok":False,"status":"unknown_subject","supported_subjects":list(self.subjects)}
        with self._lock:
            engine=self._instances.get(key)
            if engine is None:
                try: engine=_ENGINE_FACTORIES[key](); self._instances[key]=engine
                except Exception as exc:
                    return {"ok":False,"status":"engine_load_failed","subject":key,"error":type(exc).__name__}
        result=engine.execute(capability,payload)
        return {"subject":key,"engine_version":engine.version,**result}
    def health(self)->dict[str,Any]:
        with self._lock:
            return {"status":"ready","registered_subjects":list(self.subjects),
                    "instantiated_subjects":sorted(self._instances)}
def create_global_core()->GlobalCore:return GlobalCore()


@lru_cache(maxsize=1)
def get_global_core() -> GlobalCore:
    """Return the process-wide lazy router so unified engine instances persist between requests."""
    return create_global_core()
