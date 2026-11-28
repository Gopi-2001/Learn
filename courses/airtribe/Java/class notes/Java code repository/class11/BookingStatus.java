package class11;

/**
 * Lifecycle states of a Booking.
 *
 *   INITIATED         -> created, waiting to be processed.
 *   CONFIRMED         -> seats reserved AND payment succeeded, ticket issued.
 *   FAILED            -> seats were reserved but payment was declined
 *                        (seats are released back to the show).
 *   SEATS_UNAVAILABLE -> at least one requested seat was already booked by
 *                        someone else; payment is never attempted.
 *
 * Transitions are made by BookingManager and broadcast via the OBSERVER
 * pattern so listeners (Email, SMS) react automatically.
 */
public enum BookingStatus {
    INITIATED,
    CONFIRMED,
    FAILED,
    SEATS_UNAVAILABLE
}
