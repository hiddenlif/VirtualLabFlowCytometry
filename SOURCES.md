# Sources, mechanisms and limitations

| Modeled mechanism | Source | Status in this simulator |
|---|---|---|
| Fluorochrome spillover into other detectors, removed by linear compensation (inverse of the spillover matrix) | Roederer M. Spectral compensation for flow cytometry: visualization artifacts, limitations, and caveats. Cytometry 45:194-205 (2001) | Sourced mechanism; matrix entries are invented fixtures |
| Spreading error: compensated signal variance grows with the spilling signal | Roederer 2001 (above) | Sourced mechanism; modeled as variance proportional to signal (kappa) |
| Fluorescence-minus-one controls set positivity boundaries; unstained cells do not capture spread from other stains | Maecker HT, Trotter J. Flow cytometry controls, instrument setup, and the determination of positivity. Cytometry A 69:1037-1042 (2006) | Sourced practice |
| Compensation beads and cells can differ in spillover | Maecker and Trotter 2006 (above) | Sourced caveat; size of mismatch (0.88 to 1.15 per entry) is invented |
| Autofluorescence scales with cell size | General instrument behaviour | Simplified: size factor log-normal (0.3) |
| Reporting of samples, controls and acquisition | ISAC MIFlowCyt (Lee JA et al. Cytometry A 73:926-930, 2008) | Used for the acquisition record only |

Invented fixtures: marker brightness, background staining levels, population frequencies (0.3% to 2%), sample counts and budgets.

Limitations: three linear detectors, no time or batch drift, no doublets, no dead cells, no viability stain, independent events. Each sample is one biological specimen; more events reduce counting error but add no biological replicates, and no between-specimen variation is graded.
