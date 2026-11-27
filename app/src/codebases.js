/**
 * The codebases Bug Origin can bisect. The issue property `bug-origin.repo` names one; the runner
 * holds the same keys. `conventions` is shown to the agent with the bug report, so the prompt
 * stays the same for every codebase.
 */
export const CODEBASES = {
  'commons-lang': {
    name: 'Apache Commons Lang',
    commitUrl: 'https://github.com/apache/commons-lang/commit/',
    conventions: [
      'Package: the package of the class under test, using org.apache.commons.lang3 (the runner '
        + 'translates it for older commits that used org.apache.commons.lang).',
      'Class name: the simple name of the class under test followed by BugOriginTest (for a bug in '
        + 'class X the test class is XBugOriginTest, in X\'s package).',
      'Extend junit.framework.TestCase; one public method whose name starts with test.',
      'Java 5 syntax only (no lambdas, no diamond operator, no try-with-resources).',
    ],
  },
  'closure-compiler': {
    name: 'Google Closure Compiler (Java, compiles JavaScript)',
    commitUrl: 'https://github.com/google/closure-compiler/commit/',
    conventions: [
      'Most reports give JavaScript input, a compilation level and the wrong output. Reproduce them '
        + 'through the public compiler API in package com.google.javascript.jscomp: create a Compiler '
        + 'and CompilerOptions, apply the level the report names with '
        + 'CompilationLevel.X.setOptionsForCompilationLevel(options) (SIMPLE_OPTIMIZATIONS if none is '
        + 'named; for ADVANCED_OPTIMIZATIONS also set any option the report mentions), compile the '
        + 'report\'s JavaScript, and read compiler.toSource() and compiler.getErrors() / getWarnings().',
      'Inputs: old revisions use JSSourceFile.fromCode(name, code); newer ones use '
        + 'SourceFile.fromCode(name, code). Write JSSourceFile first; if check-test says it does not '
        + 'compile, use what its API list shows. Pass an empty externs file unless the report needs '
        + 'browser externs.',
      'Test class: CompilerBugOriginTest in package com.google.javascript.jscomp, unless the report '
        + 'or a comment names a specific compiler pass or class; then XBugOriginTest for that class X.',
      'Assert on what the report says is wrong: that the bad output does not appear, that code the '
        + 'report says must survive is still in the output, or that no error/crash happens. Compare '
        + 'whole outputs only if the report gives the exact expected output; whitespace differs, so '
        + 'prefer contains / does-not-contain checks on short distinctive fragments.',
      'Extend junit.framework.TestCase; one public method whose name starts with test.',
      'Java 6 syntax only (no lambdas, no diamond operator, no try-with-resources).',
    ],
  },
};

export const DEFAULT_REPO = 'commons-lang';
