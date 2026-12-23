# Report outline after the inference rule (draft, 05:36 UTC)

Rule: at inference, one forward flight of the gravitational system from an initial condition;
the answer is read off the final state (heights of moons, a photograph). Everything else
(linear read-outs, outer sampler loops, neural layers) is reported as reference only.

Summary: the rule; physical classifier (moons, moons groups, echo-trained); training by
echo; single-flight generator; moons LM; gravity inside standard networks (reference only).

1. The question and the rule
2. Computing with gravity: inputs (static mass, launch state), read-outs by observation,
   training; table of celestial-mechanics computations and their roles (existing Table 2)
3. Building blocks: softened gravity; leapfrog (symplectic, reversible); read-outs (moons,
   photograph); training by backpropagation; training by the echo (docs/drafts/echo.md);
   particle-mesh; software
4. Classifiers: setup; accuracy (physical rows first; linear read-out marked as not meeting
   the rule); echo against backpropagation; physics or discretisation; how the bodies compute
   (flight time, read-out over time, field and reservoir controls); Fashion-MNIST if run
5. Generators: single flight; IMLE training; results and no-flight control; the
   flow-matching star generator as a multi-flight reference
6. Language models: task and baselines; moons LM; no-flight control; reach and history;
   samples; linear read-out and transformers as references
7. Gravity inside standard networks (Levels 1 and 2; do not meet the rule): LM results,
   Hamiltonian LM if run; held jobs listed
8. Related work (+ Hamiltonian echo backpropagation; physical reservoir computing; IMLE)
9. Limitations
10. Engineering notes
Appendix A: reproduction
