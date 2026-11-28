package class13;

import java.util.LinkedHashMap;
import java.util.List;
import java.util.Map;

/**
 * STRATEGY — Equal split.
 * Divides the total amount equally among ALL group members.
 */
public class EqualSplitStrategy implements SplitStrategy {

    @Override
    public Map<User, Double> calculateShares(double amount, List<User> members) {
        if (members == null || members.isEmpty())
            throw new IllegalArgumentException("Group has no members to split among");
        // Round to 2 decimal places to avoid floating-point drift
        double share = Math.round((amount / members.size()) * 100.0) / 100.0;
        Map<User, Double> shares = new LinkedHashMap<>();
        for (User member : members) {
            shares.put(member, share);
        }
        return shares;
    }
}
