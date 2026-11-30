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
    String code = "var uid;function reset(){uid=Math.random();}function doStuff(){reset();var _uid=uid;if(uid<0.5){doStuff();}if(_uid!==uid){throw 'reset() was called';}}doStuff();";
    String out = compile(code, CompilationLevel.ADVANCED_OPTIMIZATIONS, "var Math; Math.random = function() {};");
    assertFalse("self comparison: " + out, out.matches(".*[^\\w$]([\\w$]+)!==\\1[^\\w$].*"));
  }
}
