/* CommonJS is intentional: this standalone Node contract check runs without a build step. */
/* eslint-disable @typescript-eslint/no-require-imports */
const assert = require("node:assert/strict");
const fs = require("node:fs");
const path = require("node:path");
const vm = require("node:vm");
const ts = require("typescript");

const calls = [];
function loadModel(relativePath) {
  const filename = path.resolve(__dirname, "..", relativePath);
  const source = ts.transpileModule(fs.readFileSync(filename, "utf8"), {
    compilerOptions: { module: ts.ModuleKind.CommonJS, target: ts.ScriptTarget.ES2022 },
  }).outputText;
  const exports = {};
  vm.runInNewContext(source, {
    exports, FormData,
    require(name) {
      assert.equal(name, "@/models/course-client");
      return { request: async (url, options) => { calls.push({ url, ...options }); return {}; } };
    },
  }, { filename });
  return exports;
}

(async () => {
  const generation = loadModel("models/quiz-generation-client.ts");
  const review = loadModel("models/instructor-course-client.ts");
  const file = new File(["document text"], "source.pdf", { type: "application/pdf" });
  await generation.generateQuizFromUpload("course-id", file, 3, "easy");
  await generation.generateQuizFromMaterial("course-id", "material-id", 5, "hard");
  for (const call of calls) {
    assert.equal(call.url, "/api/v1/quizzes/generate");
    assert.equal(call.method, "POST");
    assert.equal(call.body.get("course_id"), "course-id");
    assert.notEqual(call.body.has("file"), call.body.has("material_id"));
  }
  assert.equal(calls[0].body.get("file").name, "source.pdf");
  assert.equal(calls[0].body.get("num_questions"), "3");
  assert.equal(calls[1].body.get("material_id"), "material-id");
  assert.equal(calls[1].body.get("difficulty"), "hard");
  await review.setQuestionApproval("question-id", true);
  await review.setQuestionApproval("question-id", false);
  await review.publishQuiz("quiz-id");
  assert.equal(calls[2].url, "/api/questions/question-id/approval");
  assert.equal(calls[2].method, "PATCH");
  assert.deepEqual(JSON.parse(calls[2].body), { approved: true });
  assert.deepEqual(JSON.parse(calls[3].body), { approved: false });
  assert.equal(calls[4].url, "/api/quizzes/quiz-id/publish");
  assert.equal(calls[4].method, "PATCH");
  console.log("Quiz request contracts passed: upload, stored material, approval, unapproval, publication (no network).");
})().catch((error) => { console.error(error); process.exitCode = 1; });
