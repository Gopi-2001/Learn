package class11;

import java.util.ArrayList;
import java.util.List;

/**
 * Booking — the central aggregate.
 *
 *   - SUBJECT in the OBSERVER pattern (notifies BookingObservers on every
 *     status change).
 *   - HOLDS the BookableItem (the priced item, possibly wrapped with
 *     DECORATOR add-ons).
 *   - HOLDS a PaymentStrategy (STRATEGY pattern) — Booking just calls pay().
 *
 * Notice what Booking does NOT have:
 *   - No if/else over payment types  -> Strategy.
 *   - No reference to Email/Sms      -> Observer.
 *   - No knowledge of which extras   -> Decorator (it's all behind BookableItem).
 *
 * After construction only `status` (and the observer list) change; everything
 * else is final.
 */
public class Booking {

    private final String          bookingId;
    private final String          userName;
    private final Show            show;
    private final BookableItem    item;
    private final PaymentStrategy paymentStrategy;
    private final List<BookingObserver> observers = new ArrayList<>();

    private BookingStatus status;

    public Booking(String bookingId,
                   String userName,
                   Show show,
                   BookableItem item,
                   PaymentStrategy paymentStrategy) {
        if (bookingId == null || bookingId.isEmpty())
            throw new IllegalArgumentException("bookingId is required");
        if (userName == null || userName.isEmpty())
            throw new IllegalArgumentException("userName is required");
        if (show == null)            throw new IllegalArgumentException("show is required");
        if (item == null)            throw new IllegalArgumentException("item is required");
        if (paymentStrategy == null) throw new IllegalArgumentException("paymentStrategy is required");

        this.bookingId       = bookingId;
        this.userName        = userName;
        this.show            = show;
        this.item            = item;
        this.paymentStrategy = paymentStrategy;
        this.status          = BookingStatus.INITIATED;
    }

    // ── Getters ─────────────────────────────────────────────────────────────
    public String          getBookingId()       { return bookingId; }
    public String          getUserName()        { return userName; }
    public Show            getShow()            { return show; }
    public BookableItem    getItem()            { return item; }
    public PaymentStrategy getPaymentStrategy() { return paymentStrategy; }
    public BookingStatus   getStatus()          { return status; }

    /** Total amount payable: priced item (seats + extras) + show base price. */
    public double getTotalAmount() {
        return item.getPrice() + show.getBasePrice();
    }

    // ── Observer plumbing ───────────────────────────────────────────────────
    public void addObserver(BookingObserver observer) {
        if (observer != null) observers.add(observer);
    }

    public void removeObserver(BookingObserver observer) {
        observers.remove(observer);
    }

    private void notifyObservers() {
        for (BookingObserver o : observers) {
            o.update(this);
        }
    }

    /**
     * The single state-mutating method. Updating the status fires the
     * observer notifications so listeners always see consistent state.
     */
    public void setStatus(BookingStatus newStatus) {
        this.status = newStatus;
        System.out.println("  [BOOKING " + bookingId + "] status -> " + newStatus);
        notifyObservers();
    }

    public void printSummary() {
        System.out.println("  ┌──────────────────────────────────────────────────────────────");
        System.out.println("  │ Booking ID : " + bookingId);
        System.out.println("  │ User       : " + userName);
        System.out.println("  │ Show       : " + show);
        System.out.println("  │ Items      : " + item.getDescription());
        System.out.printf ("  │ Item total : Rs.%.2f%n", item.getPrice());
        System.out.printf ("  │ Show base  : Rs.%.2f%n", show.getBasePrice());
        System.out.printf ("  │ TOTAL      : Rs.%.2f%n", getTotalAmount());
        System.out.println("  │ Pay via    : " + paymentStrategy.getMethodName());
        System.out.println("  │ Status     : " + status);
        System.out.println("  └──────────────────────────────────────────────────────────────");
    }
}
