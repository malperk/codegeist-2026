package com.google.javascript.jscomp;
import junit.framework.TestCase;
public class CompilerBugOriginTest extends TestCase {
  public void testAlt() {
    Compiler compiler = new Compiler();
    CompilerOptions options = new CompilerOptions();
    CompilationLevel.ADVANCED_OPTIMIZATIONS.setOptionsForCompilationLevel(options);
    JSSourceFile[] ex = { JSSourceFile.fromCode("externs.js", "") };
    JSSourceFile[] in = { JSSourceFile.fromCode("input.js", "function x() { return delete a; }") };
    try { compiler.compile(ex, in, options); } catch (RuntimeException e) {
      Throwable t = e; String m = "";
      while (t != null) { m += " <" + t.getMessage() + ">"; t = t.getCause(); }
      StackTraceElement[] st = (e.getCause() != null && e.getCause().getCause() != null ? e.getCause().getCause() : e).getStackTrace();
      String s = ""; for (int i = 0; i < Math.min(4, st.length); i++) s += " @" + st[i].getClassName().replace("com.google.javascript.jscomp.", "") + "." + st[i].getMethodName();
      fail(("crash:" + m + s).replace("\n", " | "));
    }
  }
}
