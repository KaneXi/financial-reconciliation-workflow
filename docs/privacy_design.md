# Privacy Design

## Clean-room rule

The public generator does not read any external engagement data. Synthetic values are created from public scenario formulas and a fixed demonstration seed. The project does not mask, translate, perturb, shift, shuffle, sample, or statistically imitate private records.

## Blocking scanner

The privacy scanner checks:

- Chinese Unicode characters;
- absolute macOS and Windows paths;
- email, phone, identification, and bank-account-like patterns;
- secret and token patterns;
- personal-name and organization-name patterns;
- non-synthetic values in sensitive CSV fields;
- Office creator metadata;
- hidden Excel worksheets and embedded media;
- notebook files and outputs by excluding notebooks entirely;
- logs, caches, dependency directories, temporary files, and operating-system artifacts;
- symbolic links that could publish external content.

The current confidential directory name is covered without storing it: any such name contains characters rejected by the English-only and Chinese-Unicode checks.

Any finding produces a nonzero command status. Scanner messages identify the file and rule but omit matched content.

## Office controls

Sample workbooks contain visible worksheets only, no images, no external links, and no personal creator metadata. Workbook structure is validated after generation.

