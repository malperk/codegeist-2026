package com.google.javascript.jscomp;
import junit.framework.TestCase;
public class CompilerBugOriginTest extends TestCase {
  static String compile(String code, CompilationLevel level, String externs) {
    Compiler compiler = new Compiler();
    CompilerOptions options = new CompilerOptions();
    level.setOptionsForCompilationLevel(options);
    JSSourceFile[] ex = { JSSourceFile.fromCode("externs.js", externs) };
    JSSourceFile[] in = { JSSourceFile.fromCode("input.js", code) };
    compiler.compile(ex, in, options);
    return compiler.toSource().replace(" ", "").replace("\n", "");
  }
  public void testAlt() {
    String out = compile("alert(true == null ? a() : b());", CompilationLevel.ADVANCED_OPTIMIZATIONS, "function alert(x) {} function a() {} function b() {}");
    assertFalse("dead branch kept: " + out, out.contains("a()"));
  }
}
