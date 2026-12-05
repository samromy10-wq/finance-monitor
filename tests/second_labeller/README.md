# Second-person labelling

Every label in `tests/` was made by one annotator (Claude). The QA brief requires an independent second
labeller plus adjudication. This kit makes that a ~1–2 hour job for one person.

1. `python tests/second_labeller/export.py`: writes `to_label_*.csv` with the first annotator's labels **hidden**.
2. Fill in the blank columns using the rules below. Open the URL when you're unsure.
3. `python tests/second_labeller/adjudicate.py`: prints agreement (Cohen's kappa) per field and every
   disagreement. Decide each one together and record the decision in the `adjudicated` column.
4. Re-run the evaluations. They use adjudicated labels where present.

## Rules (same as the first annotator's)
- **programme** = yes if it's a student opportunity a current undergraduate could apply to: spring week or
  insight, internship (summer, off-cycle, year-round), co-op, working student, placement year, student
  event, or work experience for university students. **No** for graduate or full-time jobs,
  apprenticeships or school-leaver schemes, MBA- or PhD-only roles, staff jobs, and generic careers-page
  headings ("Internships", "Our programmes").
- **uk** = yes / no / unclear (unclear = the posting doesn't say, even on its page).
- **undergrad** = yes / no (MBA, PhD, Master's-only, school pupils) / unclear.
- **relevant** (production sample) = programme AND uk ≠ no AND undergrad ≠ no.
