package com.google.javascript.jscomp;
import junit.framework.TestCase;
public class CompilerBugOriginTest extends TestCase {
  public void testAlt() {
    Compiler compiler = new Compiler();
    CompilerOptions options = new CompilerOptions();
    CompilationLevel.ADVANCED_OPTIMIZATIONS.setOptionsForCompilationLevel(options);
    options.setWarningLevel(DiagnosticGroups.ACCESS_CONTROLS, CheckLevel.ERROR);
    options.setWarningLevel(DiagnosticGroups.CHECK_TYPES, CheckLevel.ERROR);
    options.setWarningLevel(DiagnosticGroups.CHECK_VARIABLES, CheckLevel.ERROR);
    String code = "/** @param {{text: string}} opt_data\n * @return {string} */\nfunction temp1(opt_data) { return opt_data.text; }\n"
      + "/** @param {{activity: (boolean|number|string|null|Object)}} opt_data\n * @return {string} */\n"
      + "function temp2(opt_data) {\n /** @notypecheck */\n function __inner() { return temp1(opt_data.activity); }\n return __inner();\n}\n"
      + "/** @param {{n: number, text: string, b: boolean}} opt_data\n * @return {string} */\n"
      + "function temp3(opt_data) { return 'n: ' + opt_data.n + ', t: ' + opt_data.text + '.'; }\n"
      + "function callee() { var output = temp3({ n: 0, text: 'a string', b: true }); return output; }\ncallee();";
    JSSourceFile[] ex = { JSSourceFile.fromCode("externs.js", "") };
    JSSourceFile[] in = { JSSourceFile.fromCode("input.js", code) };
    compiler.compile(ex, in, options);
    String all = "";
    for (JSError e : compiler.getErrors()) all += " [" + e.getType().key + ": " + e.description + "]";
    assertEquals(("errors:" + all).replace("\n", " | "), 0, compiler.getErrors().length);
  }
}
