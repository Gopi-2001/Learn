package class11;

import java.util.List;

/**
 * BookingManager — the small orchestrator that drives a Booking through
 * its lifecycle.
 *
 * Plain class (not a Singleton) — intentionally kept simple so the focus
 * stays on Strategy / Observer / Decorator. SRP: it reserves seats, runs
 * payment, and sets the resulting status. Booking-level state lives on
 * Booking; seat-level state lives on Show (see Show's seatLock).
 */
public class BookingManager {

    /**
     * Process a booking end-to-end:
     *   1. reserve the booking's seats on its Show — atomically, so two
     *      concurrent bookings can never both win the same seat,
     *   2. if reservation fails, stop: status -> SEATS_UNAVAILABLE
     *      (payment is never attempted for seats we don't hold),
     *   3. otherwise delegate the payment to its STRATEGY,
     *   4. set status -> CONFIRMED on success (seats stay booked), or
     *      FAILED otherwise (seats are released back to the show) —
     *      either way firing OBSERVER notifications on the Booking.
     */
    public void process(Booking booking) {
        System.out.println("\n  ▶ Processing " + booking.getBookingId()
                + " for " + booking.getUserName() + " ...");

        Show show = booking.getShow();
        List<Seat> seats = booking.getItem().getSeats();

        if (!show.reserveSeats(seats)) {
            System.out.println("    ✖ One or more seats are already booked by someone else.");
            booking.setStatus(BookingStatus.SEATS_UNAVAILABLE);
            return;
        }

        boolean paid = booking.getPaymentStrategy().pay(booking.getTotalAmount());

        if (paid) {
            booking.setStatus(BookingStatus.CONFIRMED);
        } else {
            show.releaseSeats(seats);
            booking.setStatus(BookingStatus.FAILED);
        }
    }
}
