package pt.adega.mobile

import org.junit.Assert.*
import org.junit.Test
import pt.adega.mobile.domain.*

class StabilityTest {
    @Test
    fun nsdVariantsStillRequirePrivateAddressAndProtocol() {
        assertEquals("192.168.1.1", DiscoveryCandidate.address("._ADEGA._TCP.", 9443, "1", "192.168.1.1"))
        assertNull(DiscoveryCandidate.address("._adega._tcp", 9443, "1", "8.8.8.8"))
        assertNull(DiscoveryCandidate.address("_adega._tcp.", 9443, "2", "10.0.0.1"))
        assertFalse(DiscoveryCandidate.matches("_adega._tcp.example"))
    }

    @Test
    fun batchOnlyAdjacentTextAndLimitToProtocol() {
        val q = RemoteInputQueue()
        val enter = RemoteInput.Key("Return")
        q.enqueue(listOf(RemoteInput.Text("O"), RemoteInput.Text("lá"), enter,
            RemoteInput.Text("x".repeat(256)), RemoteInput.Text("y")))
        assertFalse(q.motionFirst)
        assertEquals(RemoteInput.Text("Olá"), q.takeForWire())
        assertEquals(enter, q.takeForWire())
        assertEquals(RemoteInput.Text("x".repeat(256)), q.takeForWire())
        assertEquals(RemoteInput.Text("y"), q.takeForWire())
        q.move(1.0, 0.0)
        assertTrue(q.motionFirst)
    }
}
