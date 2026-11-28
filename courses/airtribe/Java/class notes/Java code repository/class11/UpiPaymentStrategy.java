package class11;

/** STRATEGY PATTERN — concrete Strategy: UPI. */
public class UpiPaymentStrategy implements PaymentStrategy {

    private final String upiId;

    public UpiPaymentStrategy(String upiId) {
        this.upiId = upiId;
    }

    @Override
    public boolean pay(double amount) {
        System.out.printf("    [UPI]  Charged Rs.%.2f from %s%n", amount, upiId);
        return true;
    }

    @Override
    public String getMethodName() { return "UPI"; }
}
