package class13;

import java.util.Map;

/**
 * FACTORY PATTERN — creates the correct SplitStrategy.
 *
 * Callers use these static methods instead of calling `new XxxStrategy()`
 * directly.  This centralises construction and keeps client code free of
 * concrete strategy class names.  (OCP: add new split type = new method here,
 * no changes in ExpenseManager or anywhere else.)
 */
public class SplitStrategyFactory {

    private SplitStrategyFactory() {}

    public static SplitStrategy createEqual() {
        return new EqualSplitStrategy();
    }

    public static SplitStrategy createExact(Map<User, Double> exactShares) {
        return new ExactSplitStrategy(exactShares);
    }

    public static SplitStrategy createPercentage(Map<User, Double> percentages) {
        return new PercentageSplitStrategy(percentages);
    }
}
