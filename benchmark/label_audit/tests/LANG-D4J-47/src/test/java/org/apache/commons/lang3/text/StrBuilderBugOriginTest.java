package org.apache.commons.lang3.text;
import junit.framework.TestCase;
public class StrBuilderBugOriginTest extends TestCase {
    public void testAlt() {
        StrBuilder sb = new StrBuilder();
        sb.setNullText(null);
        try {
            sb.appendFixedLengthPadRight(null, 5, '-');
            sb.appendFixedLengthPadLeft(null, 5, '-');
        } catch (NullPointerException e) {
            fail("NPE with null text (old method names)");
        }
    }
}
