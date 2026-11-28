package class11;

/** STRATEGY PATTERN — concrete Strategy: Credit Card. */
public class CreditCardPaymentStrategy implements PaymentStrategy {

    private final String holderName;
    private final String cardNumber;   // never log the full number — masked below

    public CreditCardPaymentStrategy(String holderName, String cardNumber) {
        this.holderName = holderName;
        this.cardNumber = cardNumber;
    }

    @Override
    public boolean pay(double amount) {
        System.out.printf("    [CARD] Charged Rs.%.2f to %s's card ****%s%n",
                amount, holderName, last4());
        return true;
    }

    @Override
    public String getMethodName() { return "Credit Card"; }

    private String last4() {
        return cardNumber.length() < 4
                ? cardNumber
                : cardNumber.substring(cardNumber.length() - 4);
    }
}
