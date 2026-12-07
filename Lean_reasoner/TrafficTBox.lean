/-
  TrafficTBox.lean
  A.U.T.O. Traffic Ontology TBOX — Class Hierarchy and Subsumption Inference.

  This module encodes the TBOX (terminological box) of the A.U.T.O. traffic
  ontology as decidable functions in Lean 4. No ABox data is included.

  Key components:
  1. `directParents` — direct superclass lookup table
  2. `isSubclassOf` — transitive subsumption check
  3. `hasTypeWithInheritance` — type check with TBOX inference
  4. `allKnownClasses` — enumeration of all concept names
-/

namespace TrafficTBox

-- ====================================================================
-- 1. Known Concept Names in the A.U.T.O. Ontology
-- ====================================================================

/-- All known class names in the A.U.T.O. traffic ontology TBOX.
    Used for exhaustive type inheritance checking. -/
def allKnownClasses : List String := [
  -- L4 Core / L4 DE: Dynamic traffic participants & vehicle parts
  "Vehicle",
  "Passenger_Car",
  "Two_Wheeler",
  "Bicycle",
  "Motorcycle",
  "Truck",
  "Bus",
  "Parking_Vehicle",
  "Vulnerable_Road_User",
  "Pedestrian",
  "Bicyclist",
  "Moving_Dynamical_Object",
  "Dynamical_Object",
  "Traffic_Participant",
  "Vehicle_Light",
  "Brake_Light",
  "Indicator_Light_Left",
  "Indicator_Light_Right",
  -- L1 Core / L1 DE: Road infrastructure & traffic signs
  "Road_Element",
  "Road",
  "Urban_Road",
  "item_2_Lane_Road",
  "Lane",
  "Driveable_Lane",
  "Non_Driveable_Lane",
  "Bikeway_Lane",
  "Divider_Lane",
  "Pedestrian_Way",
  "Walkway",
  "Pedestrian_Crossing",
  "Crossing",
  "Intersection",
  "Line_Marker",
  "Wait_Line",
  "Traffic_Sign",
  "Light_Sign",
  "Vehicle_Traffic_Light",
  "Broken_Light_Sign",
  -- L6 DE: Communication / Signals
  "Signal",
  "Turn_Signal",
  "Left_Turn_Signal",
  "Right_Turn_Signal",
  "Red_Light",
  "Green_Light",
  "Red_Amber_Light",
  -- Physics / Geometry
  "Geometry"
]

-- ====================================================================
-- 2. TBOX Class Hierarchy (Direct Parents)
-- ====================================================================

/-- Direct parent classes for each concept in the A.U.T.O. ontology.
    This encodes the SubClassOf axioms of the TBOX. -/
def directParents : String → List String
  -- Vehicle subclasses
  | "Passenger_Car"          => ["Vehicle"]
  | "Bicycle"                => ["Two_Wheeler"]
  | "Two_Wheeler"            => ["Vehicle"]
  | "Motorcycle"             => ["Two_Wheeler"]
  | "Truck"                  => ["Vehicle"]
  | "Bus"                    => ["Vehicle"]
  | "Parking_Vehicle"        => ["Vehicle"]
  -- Vehicle lights
  | "Brake_Light"            => ["Vehicle_Light"]
  | "Indicator_Light_Left"   => ["Vehicle_Light"]
  | "Indicator_Light_Right"  => ["Vehicle_Light"]
  -- VRU subclasses
  | "Pedestrian"             => ["Vulnerable_Road_User"]
  | "Bicyclist"              => ["Vulnerable_Road_User"]
  -- Higher-level traffic participant hierarchy
  | "Vehicle"                => ["Traffic_Participant", "Dynamical_Object"]
  | "Vulnerable_Road_User"   => ["Traffic_Participant", "Dynamical_Object"]
  | "Moving_Dynamical_Object" => ["Dynamical_Object"]
  | "Dynamical_Object"       => ["Traffic_Participant"]
  -- Road infrastructure hierarchy
  | "Urban_Road"             => ["Road"]
  | "item_2_Lane_Road"       => ["Road"]
  | "Road"                   => ["Road_Element"]
  | "Driveable_Lane"         => ["Lane"]
  | "Non_Driveable_Lane"     => ["Lane"]
  | "Bikeway_Lane"           => ["Lane"]
  | "Divider_Lane"           => ["Non_Driveable_Lane"]
  | "Lane"                   => ["Road_Element"]
  | "Walkway"                => ["Pedestrian_Way"]
  | "Pedestrian_Crossing"    => ["Pedestrian_Way"]
  | "Crossing"               => ["Road_Element"]
  | "Intersection"           => ["Road_Element"]
  | "Pedestrian_Way"         => ["Road_Element"]
  | "Wait_Line"              => ["Line_Marker"]
  | "Line_Marker"            => ["Road_Element"]
  -- Traffic signs & traffic lights
  | "Vehicle_Traffic_Light"  => ["Light_Sign"]
  | "Broken_Light_Sign"      => ["Light_Sign"]
  | "Light_Sign"             => ["Traffic_Sign"]
  | "Traffic_Sign"           => ["Road_Element"]
  -- Signal hierarchy
  | "Left_Turn_Signal"       => ["Turn_Signal"]
  | "Right_Turn_Signal"      => ["Turn_Signal"]
  | "Turn_Signal"            => ["Signal"]
  | "Red_Light"              => ["Signal"]
  | "Green_Light"            => ["Signal"]
  | "Red_Amber_Light"        => ["Signal"]
  | _                        => []

-- ====================================================================
-- 3. Transitive Subsumption (isSubclassOf)
-- ====================================================================

/-- Transitive subclass check with bounded recursion depth.
    `fuel` prevents infinite loops in case of cyclic axioms.
    Depth 10 is sufficient for the A.U.T.O. hierarchy (max depth ~5). -/
def isSubclassOfAux (fuel : Nat) (sub parent : String) : Bool :=
  if sub == parent then true
  else match fuel with
    | 0 => false
    | fuel' + 1 =>
      (directParents sub).any (fun p => isSubclassOfAux fuel' p parent)

/-- Check if `sub` is a subclass of (or equal to) `parent` in the TBOX.
    Uses transitive closure of the SubClassOf axioms. -/
def isSubclassOf (sub parent : String) : Bool :=
  isSubclassOfAux 10 sub parent

-- ====================================================================
-- 4. Type Checking with TBOX Inheritance
-- ====================================================================

/-- Check whether an individual has a given type, considering TBOX inheritance.
    `hasTypeRaw` is the raw type assertion function (direct ABox assertions only).
    Returns true if:
    - The individual directly has the queried type, OR
    - The individual has some type `c` where `c ⊑ className` in the TBOX. -/
def hasTypeWithInheritance
    (hasTypeRaw : String → Nat → Bool)
    (className : String)
    (t : Nat) : Bool :=
  hasTypeRaw className t ||
  allKnownClasses.any (fun c => hasTypeRaw c t && isSubclassOf c className)

-- ====================================================================
-- 5. Utility: Collect All Supertypes
-- ====================================================================

/-- Returns all supertypes of a class (including itself), computed via
    transitive closure. Useful for expanding type annotations. -/
def allSupertypes (className : String) : List String :=
  allKnownClasses.filter (fun parent => isSubclassOf className parent)

-- ====================================================================
-- Self-tests (evaluated at compile time)
-- ====================================================================

-- Passenger_Car ⊑ Vehicle
#guard isSubclassOf "Passenger_Car" "Vehicle" == true
-- Pedestrian ⊑ Vulnerable_Road_User
#guard isSubclassOf "Pedestrian" "Vulnerable_Road_User" == true
-- Pedestrian ⊑ Traffic_Participant (transitive)
#guard isSubclassOf "Pedestrian" "Traffic_Participant" == true
-- Vehicle ⊑ Pedestrian (not a subclass)
#guard isSubclassOf "Vehicle" "Pedestrian" == false
-- Reflexivity
#guard isSubclassOf "Vehicle" "Vehicle" == true
-- Driveable_Lane ⊑ Road_Element (transitive: Lane → Road_Element)
#guard isSubclassOf "Driveable_Lane" "Road_Element" == true
-- Left_Turn_Signal ⊑ Signal (transitive: Turn_Signal → Signal)
#guard isSubclassOf "Left_Turn_Signal" "Signal" == true
-- Bicycle ⊑ Vehicle (transitive: Two_Wheeler → Vehicle)
#guard isSubclassOf "Bicycle" "Vehicle" == true
-- Pedestrian_Crossing ⊑ Road_Element (transitive: Pedestrian_Way → Road_Element)
#guard isSubclassOf "Pedestrian_Crossing" "Road_Element" == true
-- Vehicle_Traffic_Light ⊑ Traffic_Sign (transitive: Light_Sign → Traffic_Sign)
#guard isSubclassOf "Vehicle_Traffic_Light" "Traffic_Sign" == true
-- Red_Light ⊑ Signal
#guard isSubclassOf "Red_Light" "Signal" == true
-- Brake_Light ⊑ Vehicle_Light
#guard isSubclassOf "Brake_Light" "Vehicle_Light" == true

end TrafficTBox
