import Lake
open Lake DSL

package lean_reasoner where
  -- Hybrid Python↔Lean ontology reasoner for A.U.T.O. traffic ontology

lean_lib TrafficTBox where
  -- TBOX: class hierarchy, subclass inference, type inheritance

@[default_target]
lean_lib TrafficRules where
  -- LTLf temporal operators and 4 benchmark traffic rules
  -- Depends on TrafficTBox (via `import TrafficTBox` in TrafficRules.lean)
