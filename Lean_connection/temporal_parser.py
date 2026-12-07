"""
temporal_parser.py - Parser for Temporal Knowledge Bases (.kbs) and Temporal Conjunctive Queries (.tcq).

Supports:
1. Parsing .kbs files containing an ordered sequence of OWL2 ABox snapshots.
2. Parsing .tcq / .mtcq files adhering to Metric Temporal Conjunctive Query syntax (Topllet format).
3. Building a unified TemporalOntologyModel with discrete time-step assertions.
"""

from __future__ import annotations
import os
import re
from dataclasses import dataclass, field
from typing import Dict, List, Set, Optional, Tuple, Any

from Lean_connection.owl_parser import (
    OWLParser, OntologyModel, ClassInfo, SubClassAxiom, sanitize_lean_name
)


# =====================================================================
# 1. TCQ AST & Parser
# =====================================================================

@dataclass
class QueryAtom:
    prefix: str
    name: str
    arguments: List[str]  # e.g. ["?x"] or ["?x", "?v"] or ["?x", "s"]

    @property
    def is_concept(self) -> bool:
        return len(self.arguments) == 1

    @property
    def is_role(self) -> bool:
        return len(self.arguments) == 2

    def __str__(self) -> str:
        args_str = ", ".join(self.arguments)
        return f"{self.prefix}:{self.name}({args_str})"


@dataclass
class TCQFormula:
    """
    AST node for temporal formula:
    op: "ATOM" | "AND" | "NOT" | "G" | "F" | "X" | "U" | "METRIC_U"
    """
    op: str
    atom: Optional[QueryAtom] = None
    left: Optional['TCQFormula'] = None
    right: Optional['TCQFormula'] = None
    bound_a: Optional[int] = None
    bound_b: Optional[int] = None

    def get_variables_ordered(self) -> List[str]:
        """Returns all answer variables in order of appearance."""
        result: List[str] = []
        def _walk(node: Optional['TCQFormula']):
            if not node:
                return
            if node.atom:
                for arg in node.atom.arguments:
                    if arg.startswith("?") and arg not in result:
                        result.append(arg)
            _walk(node.left)
            _walk(node.right)
        _walk(self)
        return result

    def get_variables(self) -> Set[str]:
        """Returns all answer variables (starting with '?') in the formula."""
        return set(self.get_variables_ordered())

    def __str__(self) -> str:
        if self.op == "ATOM":
            return str(self.atom)
        elif self.op == "AND":
            return f"({self.left} ∧ {self.right})"
        elif self.op == "NOT":
            return f"¬({self.left})"
        elif self.op == "G":
            return f"G({self.left})"
        elif self.op == "F":
            return f"F({self.left})"
        elif self.op == "X":
            return f"X({self.left})"
        elif self.op == "U":
            return f"({self.left} U {self.right})"
        elif self.op == "METRIC_U":
            return f"({self.left} U_[{self.bound_a},{self.bound_b}] {self.right})"
        return f"UNKNOWN({self.op})"


@dataclass
class ParsedTCQ:
    name: str
    description: str
    prefixes: Dict[str, str] = field(default_factory=dict)
    formula: Optional[TCQFormula] = None

    @property
    def answer_variables(self) -> List[str]:
        if not self.formula:
            return []
        return self.formula.get_variables_ordered()


class TCQParser:
    """Recursive descent parser for Topllet-compatible .tcq / .mtcq files."""

    def __init__(self):
        self.tokens: List[Tuple[str, str]] = []
        self.pos: int = 0

    def parse_file(self, file_path: str) -> ParsedTCQ:
        with open(file_path, "r", encoding="utf-8") as f:
            content = f.read()
        name = os.path.splitext(os.path.basename(file_path))[0]
        return self.parse_string(content, default_name=name)

    def parse_string(self, content: str, default_name: str = "query") -> ParsedTCQ:
        lines = content.splitlines()
        description_lines = []
        prefix_dict: Dict[str, str] = {}
        body_lines = []

        for line in lines:
            stripped = line.strip()
            if not stripped:
                continue
            if stripped.startswith("#"):
                description_lines.append(stripped.lstrip("#").strip())
            elif stripped.upper().startswith("PREFIX"):
                # e.g. PREFIX l4c: <http://purl.org/auto/l4_core#>
                m = re.match(r"PREFIX\s+([a-zA-Z0-9_-]+):\s*<([^>]+)>", stripped, re.IGNORECASE)
                if m:
                    prefix_dict[m.group(1)] = m.group(2)
            else:
                body_lines.append(line)

        description = " ".join(description_lines) if description_lines else default_name
        body_text = "\n".join(body_lines)

        tokens = self._tokenize(body_text)
        self.tokens = tokens
        self.pos = 0

        formula = self._parse_formula()
        return ParsedTCQ(
            name=default_name,
            description=description,
            prefixes=prefix_dict,
            formula=formula
        )

    def _tokenize(self, text: str) -> List[Tuple[str, str]]:
        token_specification = [
            ("PREFIX_DEF", r"PREFIX\s+[a-zA-Z0-9_-]+:\s*<[^>]+>"),
            ("METRIC_U", r"U_\[\s*\d+\s*,\s*\d+\s*\]"),
            ("NEXT_STRONG", r"X\[!\]"),
            ("NEXT", r"X"),
            ("GLOBALLY", r"G"),
            ("FINALLY", r"F"),
            ("UNTIL", r"U"),
            ("NOT", r"!"),
            ("AND", r"\^|&"),
            ("LPAREN", r"\("),
            ("RPAREN", r"\)"),
            ("COMMA", r","),
            ("ATOM_IDENT", r"[a-zA-Z0-9_-]+:[a-zA-Z0-9_#-]+"),
            ("IDENT", r"\?[a-zA-Z0-9_]+|[a-zA-Z0-9_]+"),
            ("SKIP", r"[ \t\n\r]+"),
            ("COMMENT", r"#[^\n]*"),
        ]
        tok_regex = "|".join(f"(?P<{pair[0]}>{pair[1]})" for pair in token_specification)
        tokens = []
        for mo in re.finditer(tok_regex, text):
            kind = mo.lastgroup
            val = mo.group()
            if kind in ("SKIP", "COMMENT", "PREFIX_DEF"):
                continue
            tokens.append((kind, val))
        return tokens

    def _peek(self) -> Optional[Tuple[str, str]]:
        if self.pos < len(self.tokens):
            return self.tokens[self.pos]
        return None

    def _consume(self, expected_kind: Optional[str] = None) -> Tuple[str, str]:
        if self.pos >= len(self.tokens):
            raise SyntaxError(f"Unexpected end of input, expected {expected_kind}")
        tok = self.tokens[self.pos]
        if expected_kind and tok[0] != expected_kind:
            raise SyntaxError(f"Expected {expected_kind}, got {tok[0]} ('{tok[1]}') at pos {self.pos}")
        self.pos += 1
        return tok

    def _parse_formula(self) -> TCQFormula:
        return self._parse_and()

    def _parse_and(self) -> TCQFormula:
        left = self._parse_until()
        while True:
            peek = self._peek()
            if peek and peek[0] == "AND":
                self._consume("AND")
                right = self._parse_until()
                left = TCQFormula(op="AND", left=left, right=right)
            else:
                break
        return left

    def _parse_until(self) -> TCQFormula:
        left = self._parse_unary()
        peek = self._peek()
        if peek:
            if peek[0] == "UNTIL":
                self._consume("UNTIL")
                right = self._parse_until()
                return TCQFormula(op="U", left=left, right=right)
            elif peek[0] == "METRIC_U":
                val = self._consume("METRIC_U")[1]
                m = re.search(r"U_\[\s*(\d+)\s*,\s*(\d+)\s*\]", val)
                if not m:
                    raise SyntaxError(f"Invalid metric until syntax: {val}")
                a, b = int(m.group(1)), int(m.group(2))
                right = self._parse_until()
                return TCQFormula(op="METRIC_U", left=left, right=right, bound_a=a, bound_b=b)
        return left

    def _parse_unary(self) -> TCQFormula:
        peek = self._peek()
        if not peek:
            raise SyntaxError("Unexpected end of formula")

        if peek[0] == "NOT":
            self._consume("NOT")
            child = self._parse_unary()
            return TCQFormula(op="NOT", left=child)
        elif peek[0] == "GLOBALLY":
            self._consume("GLOBALLY")
            child = self._parse_unary()
            return TCQFormula(op="G", left=child)
        elif peek[0] == "FINALLY":
            self._consume("FINALLY")
            child = self._parse_unary()
            return TCQFormula(op="F", left=child)
        elif peek[0] in ("NEXT", "NEXT_STRONG"):
            self._consume()
            child = self._parse_unary()
            return TCQFormula(op="X", left=child)
        elif peek[0] == "LPAREN":
            self._consume("LPAREN")
            expr = self._parse_formula()
            self._consume("RPAREN")
            return expr
        elif peek[0] == "ATOM_IDENT":
            return self._parse_atom()
        else:
            raise SyntaxError(f"Unexpected token in formula: {peek}")

    def _parse_atom(self) -> TCQFormula:
        tok = self._consume("ATOM_IDENT")
        parts = tok[1].split(":", 1)
        prefix, name = parts[0], parts[1]

        self._consume("LPAREN")
        args: List[str] = []
        first_arg = self._consume("IDENT")[1]
        args.append(first_arg)

        while True:
            peek = self._peek()
            if peek and peek[0] == "COMMA":
                self._consume("COMMA")
                next_arg = self._consume("IDENT")[1]
                args.append(next_arg)
            else:
                break
        self._consume("RPAREN")

        atom = QueryAtom(prefix=prefix, name=name, arguments=args)
        return TCQFormula(op="ATOM", atom=atom)


# =====================================================================
# 2. KBS & Temporal Ontology Model
# =====================================================================

@dataclass
class TimeStepData:
    step_index: int
    file_name: str
    file_path: str
    # (individual, class_name)
    class_assertions: Set[Tuple[str, str]] = field(default_factory=set)
    # (subject, property_name, object)
    property_assertions: Set[Tuple[str, str, str]] = field(default_factory=set)


@dataclass
class TemporalOntologyModel:
    """Represents an entire discrete-time traffic scenario over t = 0..T."""
    kbs_path: str
    total_steps: int
    classes: Dict[str, ClassInfo] = field(default_factory=dict)
    individuals: Set[str] = field(default_factory=set)
    object_properties: Set[str] = field(default_factory=set)
    subclass_axioms: List[SubClassAxiom] = field(default_factory=list)
    time_steps: List[TimeStepData] = field(default_factory=list)

    def is_subclass_of(self, sub: str, parent: str) -> bool:
        if sub == parent:
            return True
        visited = set()
        queue = [sub]
        while queue:
            curr = queue.pop(0)
            if curr == parent:
                return True
            if curr in visited:
                continue
            visited.add(curr)
            if curr in self.classes:
                queue.extend(self.classes[curr].parents)
            for ax in self.subclass_axioms:
                if ax.sub_class == curr and ax.super_class not in visited:
                    queue.append(ax.super_class)
        return False

    def get_individual_types_at(self, ind: str, t: int) -> Set[str]:
        if t < 0 or t >= len(self.time_steps):
            return set()
        step = self.time_steps[t]
        types = set()
        for i_name, c_name in step.class_assertions:
            if i_name == ind:
                types.add(c_name)

        # Collect all known classes from classes and subclass axioms
        all_class_names = set(self.classes.keys())
        for ax in self.subclass_axioms:
            all_class_names.add(ax.sub_class)
            all_class_names.add(ax.super_class)

        # expand with superclasses
        expanded = set()
        for t_name in types:
            expanded.add(t_name)
            for c_name in all_class_names:
                if self.is_subclass_of(t_name, c_name):
                    expanded.add(c_name)
        return expanded

    def has_relation_at(self, prop: str, subj: str, obj: str, t: int) -> bool:
        if t < 0 or t >= len(self.time_steps):
            return False
        step = self.time_steps[t]
        return (subj, prop, obj) in step.property_assertions


class KBSParser:
    """Parses .kbs files and resolves chronological OWL ABox frames."""

    def __init__(self, owl_parser: Optional[OWLParser] = None):
        self.owl_parser = owl_parser or OWLParser()

    def parse_kbs(self, kbs_path: str, max_frames: Optional[int] = None) -> TemporalOntologyModel:
        if not os.path.exists(kbs_path):
            raise FileNotFoundError(f"KBS file not found: {kbs_path}")

        base_dir = os.path.dirname(os.path.abspath(kbs_path))
        frame_files: List[str] = []

        with open(kbs_path, "r", encoding="utf-8") as f:
            for line in f:
                line = line.strip()
                if line and not line.startswith("#"):
                    frame_files.append(line)

        if max_frames and max_frames > 0:
            frame_files = frame_files[:max_frames]

        total_steps = len(frame_files)
        time_steps: List[TimeStepData] = []
        all_individuals: Set[str] = set()
        all_classes: Dict[str, ClassInfo] = {}
        all_properties: Set[str] = set()
        all_subclasses: List[SubClassAxiom] = []

        # Find optional scenery file in same directory (prefer <kbs_stem>_scenery.owl)
        kbs_stem = os.path.splitext(os.path.basename(kbs_path))[0]
        preferred_scenery = os.path.join(base_dir, f"{kbs_stem}_scenery.owl")
        scenery_file = None
        if os.path.exists(preferred_scenery):
            scenery_file = preferred_scenery
        else:
            for cand in sorted(os.listdir(base_dir)):
                if "scenery" in cand.lower() and cand.endswith(".owl"):
                    scenery_file = os.path.join(base_dir, cand)
                    break

        static_class_assertions: Set[Tuple[str, str]] = set()
        static_property_assertions: Set[Tuple[str, str, str]] = set()

        if scenery_file and os.path.exists(scenery_file):
            # Use a fresh OWLParser so triples never leak across files or scenarios
            scenery_model = OWLParser().parse_files([scenery_file])
            all_classes.update(scenery_model.classes)
            all_subclasses.extend(scenery_model.subclass_axioms)
            for ind_name, ind_info in scenery_model.individuals.items():
                all_individuals.add(ind_name)
                for t_name in ind_info.types:
                    static_class_assertions.add((ind_name, t_name))
            for passert in scenery_model.property_assertions:
                all_individuals.add(passert.subject)
                all_individuals.add(passert.object)
                all_properties.add(passert.property)
                static_property_assertions.add(
                    (passert.subject, passert.property, passert.object)
                )

        for step_idx, fname in enumerate(frame_files):
            fpath = os.path.join(base_dir, fname)
            if not os.path.exists(fpath):
                fpath = fname if os.path.exists(fname) else fpath

            # Parse each frame into its own isolated RDFLib graph
            model = OWLParser().parse_files([fpath])

            all_classes.update(model.classes)
            for ax in model.subclass_axioms:
                if ax not in all_subclasses:
                    all_subclasses.append(ax)

            step_data = TimeStepData(
                step_index=step_idx,
                file_name=fname,
                file_path=fpath,
                class_assertions=set(static_class_assertions),
                property_assertions=set(static_property_assertions),
            )

            for ind_name, ind_info in model.individuals.items():
                all_individuals.add(ind_name)
                for t_name in ind_info.types:
                    step_data.class_assertions.add((ind_name, t_name))

            for passert in model.property_assertions:
                all_individuals.add(passert.subject)
                all_individuals.add(passert.object)
                all_properties.add(passert.property)
                step_data.property_assertions.add(
                    (passert.subject, passert.property, passert.object)
                )

            time_steps.append(step_data)

        # Standard traffic hierarchy fallbacks if missing from partial frames
        default_subclasses = [
            SubClassAxiom("Passenger_Car", "Vehicle"),
            SubClassAxiom("Bicycle", "Two_Wheeler"),
            SubClassAxiom("Two_Wheeler", "Vehicle"),
            SubClassAxiom("Motorcycle", "Vehicle"),
            SubClassAxiom("Pedestrian", "Vulnerable_Road_User"),
            SubClassAxiom("Bicyclist", "Vulnerable_Road_User"),
            SubClassAxiom("Pedestrian_Crossing", "Pedestrian_Way"),
            SubClassAxiom("Bikeway_Lane", "Lane"),
            SubClassAxiom("Wait_Line", "Road_Element"),
            SubClassAxiom("Vehicle_Traffic_Light", "Light_Sign"),
            SubClassAxiom("Broken_Light_Sign", "Light_Sign"),
            SubClassAxiom("Light_Sign", "Traffic_Sign"),
            SubClassAxiom("Red_Light", "Signal"),
            SubClassAxiom("Green_Light", "Signal"),
            SubClassAxiom("Brake_Light", "Vehicle_Light"),
        ]
        for ax in default_subclasses:
            if ax not in all_subclasses:
                all_subclasses.append(ax)

        return TemporalOntologyModel(
            kbs_path=kbs_path,
            total_steps=total_steps,
            classes=all_classes,
            individuals=all_individuals,
            object_properties=all_properties,
            subclass_axioms=all_subclasses,
            time_steps=time_steps
        )
