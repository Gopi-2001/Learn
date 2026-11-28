package class11;

/**
 * STRATEGY PATTERN — Strategy interface.
 *
 * Encapsulates "how do we charge the user?". Booking holds a reference to one
 * of these and just calls pay() — it doesn't know (and shouldn't know) the
 * difference between UPI, a credit-card gateway, etc.
 *
 * Adding NetBanking / EMI / GiftCard later  =  one new class implementing this.
 * Booking and BookingManager don't change. (OCP + DIP)
 */
public interface PaymentStrategy {

    /**
     * Attempt to charge the given amount.
     * Returns true on success, false on a soft failure (declined, etc.).
     */
    boolean pay(double amount);

    /** Short label, used in logs / receipts. */
    String getMethodName();
}
