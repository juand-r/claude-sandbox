# Appendix B. All runs

Every run with a `final.json`, in alphabetical order. Parameters are as counted by the training script (for the field control this includes 192 unused launch velocities). Training time is wall-clock hours on 2 threads, with another job running.

| run | kind | parameters | result | hours |
|:--------------------|:-------------|-------:|:------------------------------------|-----:|
| `lm_grav_nbody` | language model | 582,624 | val loss 1.890 nats/char | 1.04 |
| `lm_grav_restr` | language model | 594,912 | val loss 1.924 nats/char | 0.58 |
| `lm_grav_rv` | language model | 693,168 | val loss 1.740 nats/char | 0.31 |
| `lm_newtonian` | language model | 7,209 | val loss 2.101 nats/char | 0.94 |
| `lm_newtonian_T0` | language model | 7,209 | val loss 2.480 nats/char | 0.00 |
| `lm_softmax` | language model | 816,000 | val loss 1.566 nats/char | 0.26 |
| `nc_mnist_h64_field` | classifier (Level 0) | 2,315 | test accuracy 91.89% | 0.10 |
| `nc_mnist_h64_free` | classifier (Level 0) | 4,235 | test accuracy 97.12% | 1.37 |
| `nc_mnist_h64_inter` | classifier (Level 0) | 4,299 | test accuracy 97.08% (final evaluation rerun after the restart) | 1.43 |
| `pilot_flow_stars` | generator | 8,453 | class accuracy 77.0%, CNN-FD 540.5 (floor 44.3) | 0.06 |
| `pilot_nc` | classifier (Level 0) | 2,123 | test accuracy 76.26% | 0.02 |
