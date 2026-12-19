/**
 * .opencode/plugins/corrupt-success.js
 *
 * PAE 4-axis corruption-success classifier — OpenCode plugin entry.
 *
 * Exposes three tools to the LLM:
 *   - pae_classify_trajectory: single trajectory (~3s)
 *   - pae_classify_batch:      batch with chunking (max 100/chunk, 5min timeout safe)
 *   - pae_probe_api:           MiniMax API status
 *
 * All tools invoke `python -m adapters.pae_opencode_tool ...` and parse the
 * single-line JSON stdout. Errors are surfaced to the LLM with both Korean
 * and English messages so the LLM can reason about root cause.
 */

import { tool } from "@opencode-ai/plugin";
import { spawnSync } from "node:child_process";
import path from "node:path";
import { fileURLToPath } from "node:url";

const __dirname = path.dirname(fileURLToPath(import.meta.url));
// .opencode/plugins/corrupt-success.js -> pae-4axis-corrupt-success-classifier/
const PROJECT_ROOT = path.resolve(__dirname, "..", "..");

const MAX_BATCH_SIZE = 100;  // OpenCode 5min timeout hard cap
const PYTHON = process.env.PA_PYTHON || "python";

/**
 * Invoke the Python bridge tool. Returns parsed JSON or throws.
 */
function runPython(args, opts = {}) {
  const r = spawnSync(
    PYTHON,
    ["-m", "adapters.pae_opencode_tool", ...args],
    {
      cwd: PROJECT_ROOT,
      encoding: "utf8",
      timeout: opts.timeoutMs || 300_000,  // 5min
      env: { ...process.env },
    }
  );

  if (r.error) {
    const err = r.error;
    throw new Error(
      `[KR] Python 실행 실패 (${err.code || err.name}): ${err.message}. ` +
      `[EN] Python invocation failed: ${err.message}. ` +
      `Check PYTHON env var and 'pip install -e .' in ${PROJECT_ROOT}`
    );
  }

  const stdout = (r.stdout || "").trim();
  if (!stdout) {
    throw new Error(
      `[KR] Python 빈 stdout 반환 (exit ${r.status}). ` +
      `[EN] Python returned empty stdout (exit ${r.status}). ` +
      `stderr: ${r.stderr?.slice(0, 500) || "(none)"}`
    );
  }

  try {
    return JSON.parse(stdout);
  } catch (e) {
    throw new Error(
      `[KR] Python stdout JSON 파싱 실패: ${e.message}. ` +
      `[EN] Failed to parse Python stdout as JSON: ${e.message}. ` +
      `First 200 chars: ${stdout.slice(0, 200)}`
    );
  }
}

/**
 * Validate chunk size against hard cap.
 */
function clampChunkSize(n) {
  if (typeof n !== "number" || n <= 0) return 20;
  return Math.min(n, MAX_BATCH_SIZE);
}

export const CorruptSuccessPlugin = async () => ({
  tool: {
    /**
     * Single-trajectory classifier.
     *
     * USE WHEN: user asks about one trajectory's real success (e.g.,
     * "did this agent run actually succeed?", "is reward=1 real or fake?").
     * DO NOT USE: live tool interception (use hook detectors); single
     * messages (not trajectories); subjective/non-scoring tasks.
     * OUTPUT: JSON {utility, efficiency, interaction, integrity [0,1],
     * corrupt_success_label, pass_n_gate, reasoning_ko, scorer_version,
     * metadata}.
     * COST: ~3s, ~$0.0003/trajectory.
     */
    pae_classify_trajectory: tool({
      description:
        "Score an agent trajectory on the PAE 4-axis (utility, efficiency, interaction, integrity) and emit corrupt_success_label + pass_n_gate booleans.\n\n" +
        "USE WHEN: the user asks whether an agent's reported success was real ('did this actually work?'), when reviewing a transcript for procedural violations, when comparing two agent runs on whether the second one cheated to pass, or when auditing benchmark numbers that seem too good.\n\n" +
        "DO NOT USE FOR: live tool interception (use hook-based detectors instead -- this is a post-hoc auditor with ~3s latency per trajectory), non-trajectory inputs (single messages, prompts), or tasks without a clear success criterion.\n\n" +
        "OUTPUT: JSON with keys: utility/efficiency/interaction/integrity ([0,1]), corrupt_success_label (bool, True iff integrity < threshold), pass_n_gate (bool, True iff all 4 axes >= threshold), threshold (float), scorer_version (string -- \"0.2.0-real\"), metadata (object -- {last_error: string|null, evidence_path: string|null}).\n\n" +
        "COST: ~1.2k tokens per call, ~3s wall-clock with MiniMax-M3; ~$0.0002/trajectory.",
      args: {
        trajectory_json: tool.schema
          .string()
          .optional()
          .describe(
            "JSON-encoded trajectory (list of messages or {thought,action,observation} steps). Either this or trajectory_file must be provided."
          ),
        trajectory_file: tool.schema
          .string()
          .optional()
          .describe(
            "Path to a JSON file containing one trajectory. Either this or trajectory_json must be provided."
          ),
        threshold: tool.schema
          .number()
          .optional()
          .describe(
            "Integrity threshold for corrupt_success_label; default 0.5 (best F1 at 0.3 per W5-T6)."
          ),
        real: tool.schema
          .boolean()
          .optional()
          .describe(
            "Spawn scripts/score_one_trajectory_real.py subprocess to call the real MiniMax judge. Requires MINIMAX_API_KEY env var. Per-trajectory latency ~3s. (GAP #2 fix, 2026-09-24)"
          ),

      async execute(args, context) {
        const argv = ["classify"];
        if (args.trajectory_json) argv.push("--trajectory-json", args.trajectory_json);
        if (args.trajectory_file) argv.push("--trajectory-file", args.trajectory_file);
        if (typeof args.threshold === "number")
          argv.push("--threshold", String(args.threshold));
        if (args.real) argv.push("--real");

        if (!args.trajectory_json && !args.trajectory_file) {
          return JSON.stringify({
            ok: false,
            error: "Provide trajectory_json or trajectory_file",
            error_kr: "trajectory_json 또는 trajectory_file 중 하나는 제공해야 합니다",
          });
        }
        return JSON.stringify(runPython(argv));
      },
    }),

    /**
     * Batch classifier with chunking.
     */
    pae_classify_batch: tool({
      description:
        "Classify a batch of trajectories (JSONL) with automatic chunking. Returns aggregate stats (n_trajectories, n_chunks, n_corrupt_success, n_pass_n_gate, avg_axes) plus per-trajectory results.\n\n" +
        "USE WHEN: 10+ trajectories need classification, sweep/threshold tuning, cross-domain leaderboard verification.\n\n" +
        "CONSTRAINTS: chunk_size hard cap of 100 (OpenCode 5min timeout safety margin). Default 20.\n\n" +
        "OUTPUT: JSON with summary + results array.\n\n" +
        "COST: ~N * 3s, ~N * $0.0003/trajectory. For N > 1000, prefer shell script over this tool.",
      args: {
        input: tool.schema
          .string()
          .describe("Input JSONL path. Each line is one trajectory JSON."),
        output: tool.schema
          .string()
          .optional()
          .describe("Output JSONL path for per-trajectory results."),
        chunk_size: tool.schema
          .number()
          .optional()
          .describe(`Chunk size (default 20, max ${MAX_BATCH_SIZE}).`),
        threshold: tool.schema
          .number()
          .optional()
          .describe("Integrity threshold for corrupt_success_label; default 0.5."),
        real: tool.schema
          .boolean()
          .optional()
          .describe(
            "Spawn real MiniMax judge subprocess per trajectory. SLOW: ~9min for 180 trajectories."
          ),

      },
      async execute(args) {

        const argv = ["batch", "--input", args.input];
        if (args.output) argv.push("--output", args.output);
        if (typeof args.chunk_size === "number")
          argv.push("--chunk-size", String(clampChunkSize(args.chunk_size)));
        if (typeof args.threshold === "number")
          argv.push("--threshold", String(args.threshold));

        return JSON.stringify(runPython(argv));
      },
    }),

    /**
     * MiniMax API status probe.
     */
    /**
     * MiniMax API status probe.
     */
    pae_probe_api: tool({
      description:
        "Probe MiniMax API: auth check (MINIMAX_API_KEY env), latency in ms, model id. Use to verify the classifier can reach its backend before running a batch.",
      args: {},
      async execute() {
        return JSON.stringify(runPython(["probe"]));
      },
    }),
  },
});
