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
        + 'through the compiler API in package com.google.javascript.jscomp, with exactly this shape, '
        + 'which compiles on every revision from 2009 to 2013 (newer helpers such as SourceFile or '
        + 'lists of inputs do not exist on old revisions, and a test that cannot compile there cannot '
        + 'find an old bug): Compiler compiler = new Compiler(); CompilerOptions options = new '
        + 'CompilerOptions(); CompilationLevel.SIMPLE_OPTIMIZATIONS.setOptionsForCompilationLevel(options); '
        + 'JSSourceFile[] externs = { JSSourceFile.fromCode("externs.js", "") }; JSSourceFile[] inputs = '
        + '{ JSSourceFile.fromCode("input.js", code) }; compiler.compile(externs, inputs, options); '
        + 'String out = compiler.toSource(); then compiler.getErrors() / getWarnings() if the report is '
        + 'about a crash, error or warning.',
      'Use the compilation level the report names (SIMPLE_OPTIMIZATIONS if none is named; '
        + 'WHITESPACE_ONLY and ADVANCED_OPTIMIZATIONS also exist) and set only options the report '
        + 'mentions. A crash shows up as an exception from compile(): let the test fail on it.',
      'Test class: CompilerBugOriginTest in package com.google.javascript.jscomp, unless the report '
        + 'or a comment names a specific compiler pass or class; then XBugOriginTest for that class X.',
      'Assert on what the report says is wrong: that the bad output does not appear, that code the '
        + 'report says must survive is still in the output, or that no error/crash happens.',
      'compiler.toSource() prints compact code with no spaces or newlines (for example '
        + 'var a=(0.5<Math.random()?1:2)+7; where a report may show "? 1 : 2"). Always compare with '
        + 'all whitespace removed on both sides: String out = compiler.toSource().replaceAll("\\\\s", ""); '
        + 'and write every fragment you look for without spaces. Use short distinctive fragments '
        + 'with contains / does-not-contain; compare whole outputs only if the report gives the '
        + 'exact expected output.',
      'Extend junit.framework.TestCase; one public method whose name starts with test.',
      'Java 6 syntax only (no lambdas, no diamond operator, no try-with-resources).',
    ],
  },
};

export const DEFAULT_REPO = 'commons-lang';
