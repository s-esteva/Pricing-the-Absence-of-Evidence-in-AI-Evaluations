# Raw data: NPDB Public Use Data File (not included)

The malpractice payouts in the paper (Section 3.3) come from the National Practitioner Data Bank (NPDB)
Public Use Data File, published by the Health Resources and Services Administration (HRSA).
The file is **not committed to this repository** because of the NPDB Data Use Agreement.

## How to get it

1. Go to https://www.npdb.hrsa.gov/resources/publicData.jsp and accept the Data Use Agreement.
2. Download the Medical Malpractice Payment Reports file for all professions. The version used in the paper is
   `NPDB_ALLPROFS_MMPR_2607.CSV` (538,201 records, about 68 MB; 2026 holds about 73% of a full year, so it most
   likely runs through Sept 30, 2026). Later releases add records, so numbers can shift slightly.
3. Save it in this folder as `data/raw/NPDB_ALLPROFS_MMPR_2607.CSV`, or pass its location with
   `--npdb /path/to/file.CSV`.

## Terms (summary of the Data Use Agreement)

- Do not try to identify any individual practitioner, patient or organization.
- Anyone you share the raw file with must accept the same conditions, which is why it is not posted here.

The repository only contains aggregate results derived from the file (counts, medians, means and
confidence intervals by severity group) in `results/npdb/`.

Field definitions: NPDB PUF Format Specifications,
https://www.npdb.hrsa.gov/resources/puf/pufFormatSpecifications.jsp
