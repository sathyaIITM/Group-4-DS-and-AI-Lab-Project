# Models

Model artefacts. The served Kev checkpoint `checkpoints/ep3_s2/` (LoRA adapter,
pointer head, tokenizer, training configuration and metrics; Apache-2.0) is in
git so that the evaluated configuration can be served
(`scripts/serve_kev.sh models/checkpoints/ep3_s2`). Other checkpoints are not
tracked: they are large, reproducible from the training runs in
`src/analyst/models` and `notebooks/`, and kept on the Hugging Face Hub or
Google Drive per run.

| Directory | Contents |
| --- | --- |
| `checkpoints/` | Local copies of fine-tuned Kev checkpoints (LoRA adapters) and fitted calibration temperatures, pulled from the Hugging Face Hub or Google Drive for local evaluation |

Record, for each checkpoint kept here: the base model and `--init_from`
checkpoint, the training data file and size, the epoch and learning rate, the
fitted temperature, and the commit of the training script that produced it.
This project does not fine-tune a query-writing model; only Kev (and, as a
stretch comparison, Kev-4B) is trained.
