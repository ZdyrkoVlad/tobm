"""
abox_extractor.py — Parse OWL ABox files per frame and extract relevant subsets.

Reuses the OWL parser from Lean_connection to parse RDF/XML ontologies, but
only extracts the data needed for reasoning — individual types and relations.
Provides intelligent candidate filtering by TBOX types.
"""

from __future__ import annotations
import os
import re
import sys
from dataclasses import dataclass, field
from typing import Dict, List, Set, Optional, Tuple

# Add parent directory to path for Lean_connection imports
sys.path.insert(0, os.path.join(os.path.dirname(__file__), ".."))
from Lean_connection.owl_parser import OWLParser, OntologyModel, sanitize_lean_name
from Lean_connection.temporal_parser import (
    KBSParser, TemporalOntologyModel, TCQParser, ParsedTCQ
)


# =====================================================================
# 1. Data Classes
# =====================================================================

@dataclass
class FrameData:
    """ABox data for a single time step."""
    step_index: int
    # individual_name → set of direct class names
    types: Dict[str, Set[str]] = field(default_factory=dict)
    # (subject, property, object)
    relations: Set[Tuple[str, str, str]] = field(default_factory=set)

    @property
    def individuals(self) -> Set[str]:
        result = set(self.types.keys())
        for s, _, o in self.relations:
            result.add(s)
            result.add(o)
        return result


@dataclass
class ScenarioData:
    """Complete ABox data for a temporal scenario (sequence of frames)."""
    kbs_path: str
    total_steps: int
    frames: List[FrameData] = field(default_factory=list)
    # All individuals seen across all frames
    all_individuals: Set[str] = field(default_factory=set)
    # All class names seen across all frames
    all_classes: Set[str] = field(default_factory=set)
    # All property names seen across all frames
    all_properties: Set[str] = field(default_factory=set)
    # Subclass axioms from scenery/TBox: (sub, super)
    subclass_axioms: List[Tuple[str, str]] = field(default_factory=list)

    def get_individual_types_at(self, ind: str, t: int) -> Set[str]:
        """Get direct types of an individual at time step t."""
        if t < 0 or t >= len(self.frames):
            return set()
        return self.frames[t].types.get(ind, set())

    def get_all_types_of(self, ind: str) -> Set[str]:
        """Get all types across all frames for an individual."""
        types: Set[str] = set()
        for frame in self.frames:
            types.update(frame.types.get(ind, set()))
        return types

    def has_relation_at(self, prop: str, subj: str, obj: str, t: int) -> bool:
        """Check if a relation exists at time step t."""
        if t < 0 or t >= len(self.frames):
            return False
        return (subj, prop, obj) in self.frames[t].relations


# =====================================================================
# 2. TBOX Subclass Hierarchy (mirrors TrafficTBox.lean)
# =====================================================================

# Default traffic ontology subclass axioms (must match TrafficTBox.lean)
DEFAULT_SUBCLASS_AXIOMS: List[Tuple[str, str]] = [
    ("Passenger_Car", "Vehicle"),
    ("Bicycle", "Two_Wheeler"),
    ("Two_Wheeler", "Vehicle"),
    ("Motorcycle", "Two_Wheeler"),
    ("Truck", "Vehicle"),
    ("Bus", "Vehicle"),
    ("Parking_Vehicle", "Vehicle"),
    ("Brake_Light", "Vehicle_Light"),
    ("Indicator_Light_Left", "Vehicle_Light"),
    ("Indicator_Light_Right", "Vehicle_Light"),
    ("Pedestrian", "Vulnerable_Road_User"),
    ("Bicyclist", "Vulnerable_Road_User"),
    ("Vehicle", "Traffic_Participant"),
    ("Vehicle", "Dynamical_Object"),
    ("Vulnerable_Road_User", "Traffic_Participant"),
    ("Vulnerable_Road_User", "Dynamical_Object"),
    ("Moving_Dynamical_Object", "Dynamical_Object"),
    ("Dynamical_Object", "Traffic_Participant"),
    ("Urban_Road", "Road"),
    ("item_2_Lane_Road", "Road"),
    ("Road", "Road_Element"),
    ("Driveable_Lane", "Lane"),
    ("Non_Driveable_Lane", "Lane"),
    ("Bikeway_Lane", "Lane"),
    ("Divider_Lane", "Non_Driveable_Lane"),
    ("Lane", "Road_Element"),
    ("Walkway", "Pedestrian_Way"),
    ("Pedestrian_Crossing", "Pedestrian_Way"),
    ("Crossing", "Road_Element"),
    ("Intersection", "Road_Element"),
    ("Pedestrian_Way", "Road_Element"),
    ("Wait_Line", "Line_Marker"),
    ("Line_Marker", "Road_Element"),
    ("Vehicle_Traffic_Light", "Light_Sign"),
    ("Broken_Light_Sign", "Light_Sign"),
    ("Light_Sign", "Traffic_Sign"),
    ("Traffic_Sign", "Road_Element"),
    ("Left_Turn_Signal", "Turn_Signal"),
    ("Right_Turn_Signal", "Turn_Signal"),
    ("Turn_Signal", "Signal"),
    ("Red_Light", "Signal"),
    ("Green_Light", "Signal"),
    ("Red_Amber_Light", "Signal"),
]


def _is_subclass_of(sub: str, parent: str,
                     axioms: List[Tuple[str, str]],
                     visited: Optional[Set[str]] = None) -> bool:
    """Transitive subclass check (mirrors TrafficTBox.isSubclassOf)."""
    if sub == parent:
        return True
    if visited is None:
        visited = set()
    if sub in visited:
        return False
    visited.add(sub)
    for s, p in axioms:
        if s == sub and _is_subclass_of(p, parent, axioms, visited):
            return True
    return False


# =====================================================================
# 3. Candidate Filtering per Rule
# =====================================================================

# Required types for each rule's parameters
RULE_PARAM_TYPES: Dict[str, List[Tuple[str, str]]] = {
    "01_intersecting_vru": [("x", "Vehicle"), ("v", "Vulnerable_Road_User")],
    "02_passing_parking_vehicles": [("x", "Vehicle"), ("y", "Parking_Vehicle")],
    "03_right_turn": [("x", "Vehicle"), ("l2", "Driveable_Lane")],
    "04_lane_change_no_signal": [("x", "Vehicle"), ("l1", "Driveable_Lane"), ("l2", "Driveable_Lane")],
    "05_priority_to_right": [("x", "Vehicle"), ("y", "Vehicle")],
    "06_left_turn_across_path": [("x", "Vehicle"), ("y", "Vehicle")],
    "07_crosswalk_no_yield": [("x", "Vehicle"), ("v", "Vulnerable_Road_User")],
    "08_turning_across_bike_lane": [("x", "Passenger_Car"), ("b", "Bicycle")],
    "09_red_light_violation": [("x", "Vehicle"), ("tl", "Vehicle_Traffic_Light")],
    "10_wrong_way_overtaking": [("x", "Vehicle"), ("y", "Vehicle")],
    "11_unsafe_following_rear_end": [("x", "Vehicle"), ("y", "Vehicle")],
}


def _ind_matches_type(ind: str, required_type: str, scenario: ScenarioData) -> bool:
    """Check if individual matches a required type (with TBOX subsumption)."""
    all_types = scenario.get_all_types_of(ind)
    axioms = scenario.subclass_axioms or DEFAULT_SUBCLASS_AXIOMS
    for t in all_types:
        if _is_subclass_of(t, required_type, axioms):
            return True
    return False


# Rules where Vehicle parameters must exclude static Parking_Vehicle individuals
_MOVING_VEHICLE_RULES = {
    "04_lane_change_no_signal",
    "05_priority_to_right",
    "06_left_turn_across_path",
    "07_crosswalk_no_yield",
    "09_red_light_violation",
    "10_wrong_way_overtaking",
    "11_unsafe_following_rear_end",
}


def get_candidates(scenario: ScenarioData, rule_name: str) -> List[List[str]]:
    """
    Get candidate individual tuples for a rule, pre-filtered by TBOX types.

    Returns a list of individual tuples (lists of individual names) that
    match the type requirements of the rule parameters.
    """
    # Extract just the rule identifier (e.g. "01_intersecting_vru")
    rule_key = None
    for key in RULE_PARAM_TYPES:
        if key in rule_name:
            rule_key = key
            break

    if rule_key is None:
        return []

    params = RULE_PARAM_TYPES[rule_key]
    all_inds = sorted(scenario.all_individuals)

    # Filter out geometry and reified distance helper individuals
    all_inds = [
        i for i in all_inds
        if not re.match(r"^(geometry|has_distance_to)[_0-9]*$", i.lower())
    ]

    # Build candidate pools per parameter
    pools: List[List[str]] = []
    for param_name, required_type in params:
        pool = []
        for ind in all_inds:
            if not _ind_matches_type(ind, required_type, scenario):
                continue
            if (rule_key in _MOVING_VEHICLE_RULES
                    and required_type == "Vehicle"
                    and _ind_matches_type(ind, "Parking_Vehicle", scenario)):
                continue
            pool.append(ind)
        pools.append(pool)

    # Generate cartesian product (with uniqueness constraints)
    if len(params) == 2:
        raw_tuples = [[a, b] for a in pools[0] for b in pools[1] if a != b]
    elif len(params) == 3:
        raw_tuples = [[a, b, c] for a in pools[0] for b in pools[1] for c in pools[2]
                      if a != b and a != c and b != c]
    elif len(params) == 1:
        raw_tuples = [[a] for a in pools[0]]
    else:
        return []

    if not raw_tuples:
        return []

    # Necessary relational pre-filtering across frames (sound pruning: never drops true matches)
    ever_rel: Dict[str, Set[Tuple[str, str]]] = {}
    for frame in scenario.frames:
        for subj, prop, obj in frame.relations:
            if prop not in ever_rel:
                ever_rel[prop] = set()
            ever_rel[prop].add((subj, obj))

    def has_ever(prop: str, s: str, o: str) -> bool:
        return (s, o) in ever_rel.get(prop, set())

    filtered: List[List[str]] = []
    for tup in raw_tuples:
        if rule_key == "01_intersecting_vru":
            x, v = tup
            if not (has_ever("is_in_proximity", x, v) and has_ever("has_intersecting_path", x, v)):
                continue
        elif rule_key == "02_passing_parking_vehicles":
            x, y = tup
            if not (has_ever("is_in_front_of", y, x) and has_ever("is_behind", y, x)):
                continue
        elif rule_key == "03_right_turn":
            x, l2 = tup
            if not has_ever("sfIntersects", x, l2):
                continue
        elif rule_key == "04_lane_change_no_signal":
            x, l1, l2 = tup
            if not (has_ever("is_lane_left_of", l2, l1)
                    and has_ever("sfWithin", x, l1)
                    and has_ever("sfIntersects", x, l2)):
                continue
        elif rule_key == "05_priority_to_right":
            x, y = tup
            if not (has_ever("is_right_of", y, x) and has_ever("is_near", x, y)):
                continue
        elif rule_key in ("06_left_turn_across_path", "10_wrong_way_overtaking"):
            x, y = tup
            if not (has_ever("is_in_front_of", y, x) and has_ever("is_near", x, y)):
                continue
        elif rule_key in ("07_crosswalk_no_yield", "08_turning_across_bike_lane"):
            x, v = tup
            if not (has_ever("is_in_proximity", x, v) and has_ever("is_near", x, v)):
                continue
        elif rule_key == "09_red_light_violation":
            x, tl = tup
            signed_lanes = [l for (l, t_sign) in ever_rel.get("is_signed_by", set()) if t_sign == tl]
            if not any(has_ever("sfIntersects", x, l) for l in signed_lanes):
                continue
            red_sigs = [
                sig for (t_sign, sig) in ever_rel.get("delivers_signal", set())
                if t_sign == tl and _ind_matches_type(sig, "Red_Light", scenario)
            ]
            if not red_sigs:
                continue
        elif rule_key == "11_unsafe_following_rear_end":
            x, y = tup
            if not (has_ever("is_in_front_of", y, x)
                    and has_ever("is_behind", x, y)
                    and has_ever("is_near", x, y)):
                continue
        filtered.append(tup)

    return filtered


# =====================================================================
# 4. ABox Extractor (Main Class)
# =====================================================================

class ABoxExtractor:
    """Extracts ABox data from OWL files frame-by-frame."""

    # Properties to skip in Lean (geometry, reified distances, unused dense spatial relations)
    SKIP_PROPERTIES = {
        "hasGeometry", "asWKT", "label",
        "sfDisjoint", "ehDisjoint", "rcc8dc",
        "sfTouches", "sfContains", "sfOverlaps", "sfCrosses", "sfEquals",
        "rcc8ec", "rcc8po", "rcc8tpp", "rcc8ntpp", "rcc8tppi", "rcc8ntppi", "rcc8eq",
        "is_properly_left_of", "is_properly_right_of", "is_left_of", "has_small_distance",
        "distance_from", "distance_to", "has_distance",
    }

    def __init__(self):
        self.owl_parser = OWLParser()
        self.kbs_parser = KBSParser(self.owl_parser)
        self.tcq_parser = TCQParser()

    def extract_scenario(self, kbs_path: str,
                         max_frames: Optional[int] = None) -> ScenarioData:
        """Parse a .kbs file and extract ABox data per frame."""
        temporal_model = self.kbs_parser.parse_kbs(kbs_path, max_frames=max_frames)
        return self._convert_temporal_model(temporal_model, kbs_path)

    def extract_query(self, tcq_path: str) -> ParsedTCQ:
        """Parse a .tcq query file."""
        return self.tcq_parser.parse_file(tcq_path)

    def extract_queries_dir(self, queries_dir: str) -> List[ParsedTCQ]:
        """Parse all .tcq files from a directory."""
        queries = []
        for fname in sorted(os.listdir(queries_dir)):
            if fname.endswith(".tcq"):
                queries.append(self.tcq_parser.parse_file(
                    os.path.join(queries_dir, fname)
                ))
        return queries

    def _convert_temporal_model(self, model: TemporalOntologyModel,
                                 kbs_path: str) -> ScenarioData:
        """Convert TemporalOntologyModel to our ScenarioData format."""
        frames: List[FrameData] = []
        all_individuals: Set[str] = set()
        all_classes: Set[str] = set()
        all_properties: Set[str] = set()

        for step in model.time_steps:
            frame = FrameData(step_index=step.step_index)

            for ind_name, class_name in step.class_assertions:
                clean_class = sanitize_lean_name(class_name)
                all_individuals.add(ind_name)
                all_classes.add(clean_class)
                if ind_name not in frame.types:
                    frame.types[ind_name] = set()
                frame.types[ind_name].add(clean_class)

            for subj, prop, obj in step.property_assertions:
                if subj == obj:
                    continue
                clean_prop = sanitize_lean_name(prop)
                if clean_prop.lower() in {p.lower() for p in self.SKIP_PROPERTIES}:
                    continue
                all_individuals.add(subj)
                all_individuals.add(obj)
                all_properties.add(clean_prop)
                frame.relations.add((subj, clean_prop, obj))
                if clean_prop == "is_lane_left_of":
                    all_properties.add("is_lane_right_of")
                    frame.relations.add((obj, "is_lane_right_of", subj))
                elif clean_prop == "is_lane_right_of":
                    all_properties.add("is_lane_left_of")
                    frame.relations.add((obj, "is_lane_left_of", subj))

            frames.append(frame)

        # Build subclass axioms from model + defaults
        subclass_axioms = list(DEFAULT_SUBCLASS_AXIOMS)
        for ax in model.subclass_axioms:
            sub_clean = sanitize_lean_name(ax.sub_class)
            sup_clean = sanitize_lean_name(ax.super_class)
            pair = (sub_clean, sup_clean)
            if pair not in subclass_axioms:
                subclass_axioms.append(pair)

        return ScenarioData(
            kbs_path=kbs_path,
            total_steps=model.total_steps,
            frames=frames,
            all_individuals=all_individuals,
            all_classes=all_classes,
            all_properties=all_properties,
            subclass_axioms=subclass_axioms,
        )

    def extract_relevant_subset(
        self, scenario: ScenarioData,
        candidate_inds: List[str],
        extra_individuals: Optional[Set[str]] = None
    ) -> ScenarioData:
        """
        Extract a minimal subset of the scenario containing only the
        specified individuals and their relations.

        This is the key function that prevents dumping the full ABox:
        only 2-5 individuals and their specific relations are kept.
        """
        keep = set(candidate_inds)
        if extra_individuals:
            keep.update(extra_individuals)

        # Also include any individual that has a relation to/from candidates
        # (needed for existential quantifiers like "exists r : Road")
        for frame in scenario.frames:
            for subj, prop, obj in frame.relations:
                if subj in keep or obj in keep:
                    keep.add(subj)
                    keep.add(obj)

        # Build filtered frames
        filtered_frames: List[FrameData] = []
        for frame in scenario.frames:
            filt = FrameData(step_index=frame.step_index)
            for ind, types in frame.types.items():
                if ind in keep:
                    filt.types[ind] = set(types)
            for subj, prop, obj in frame.relations:
                if subj in keep and obj in keep:
                    filt.relations.add((subj, prop, obj))
            filtered_frames.append(filt)

        return ScenarioData(
            kbs_path=scenario.kbs_path,
            total_steps=scenario.total_steps,
            frames=filtered_frames,
            all_individuals=keep,
            all_classes=scenario.all_classes,
            all_properties=scenario.all_properties,
            subclass_axioms=scenario.subclass_axioms,
        )
