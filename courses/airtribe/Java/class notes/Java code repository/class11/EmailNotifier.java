package class11;

/** OBSERVER PATTERN — concrete Observer: emails the user. */
public class EmailNotifier implements BookingObserver {

    private final String emailAddress;

    public EmailNotifier(String emailAddress) {
        this.emailAddress = emailAddress;
    }

    @Override
    public void update(Booking booking) {
        System.out.printf("    [EMAIL -> %s] Booking %s is now %s%n",
                emailAddress, booking.getBookingId(), booking.getStatus());
    }
}
