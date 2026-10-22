"""
Lean_reasoner — Hybrid Python↔Lean ontology reasoner for A.U.T.O. traffic ontology.

Uses Lean 4 as a formal reasoning kernel (TBOX + temporal rules) while Python
orchestrates ABox data frame-by-frame without copying the full ontology into Lean.
"""

from .abox_extractor import ABoxExtractor, FrameData, ScenarioData
from .lean_caller import LeanCaller
from .reasoner import LeanReasoner, ReasoningReport

__all__ = [
    "ABoxExtractor",
    "FrameData",
    "ScenarioData",
    "LeanCaller",
    "LeanReasoner",
    "ReasoningReport",
]
