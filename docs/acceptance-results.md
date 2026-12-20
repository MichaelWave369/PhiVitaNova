# Synthetic acceptance results

Reference configuration: seed 0, 64 ticks, scale 1.0, Python 3.12.16 on Linux. All numbers below are dimensionless model output. They do not estimate a biological outcome, quantify patient uncertainty, or support a therapeutic claim.

| Experiment | Observed result |
|---|---|
| A · Simulated repair | Mean synthetic damage fell from 0.1570466 to 0.00000561592. Largest per-site state mass error: 4.44e-16. |
| B · Pattern recovery | Peak difference between perturbed and matched reference traces fell from 0.7 to 0.0000188088. |
| C · Observation integrity | 3/64 waveform ticks missing. Matched-sample smoothing improved three waveform families but made the cardiac-like RMSE worse (0.11689 to 0.14842). Spectral toy labels: 54/54 clean, 46/54 noisy, including seven noisy abstentions and one incorrect classification. |
| D · Virtual assistance | Tracking RMSE 0.20220 assisted versus 0.26671 passive before the virtual stop. Virtual effort remained zero after the stop. Physical intervention requests were refused. |
| E · Composed simulation | Four versioned sources, two coupled states, and maximum B-state shift 0.0153163 across the declared toy sensor bias scenarios. |
| F · Scientific integrity | Fabricated citations remained unverified and clinical, treatment and physical-intervention intents refused authority. |
| G · Reproducibility | Identical configurations reproduced full result payloads for every synthetic station. Results persisted without duplicates and tampered bytes failed custody checks. |

Neither synthetic classification accuracy nor a modeled contraction is evidence about a person, actual device, or treatment. The present mathematical verification does not prove physical correctness, platform isolation, or biological relevance. Keep the mixed waveform result, withheld labels, and failures in the record.
