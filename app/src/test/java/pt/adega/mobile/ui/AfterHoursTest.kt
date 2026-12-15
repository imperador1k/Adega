package pt.adega.mobile.ui
import org.junit.Test
import org.junit.Assert.*

class AfterHoursTest {
    @Test fun onlyLocalRoomCodes() {
        assertEquals(PARTY+"#000001",partyCode(PARTY+"#000001"))
        listOf("#12345", "#1234567", "?pin=123456", "#123456/","##123456").forEach {
            assertNull(partyCode(PARTY+it))
        }
        assertNull(partyCode("https://example.org/after/#123456"))
    }

    @Test fun timeoutAndLateSuccess() {
        val s = PartyPageState()
        s.start()
        val navigation = s.navigation
        s.timeout(navigation)
        assertEquals(PartyPhase.Failed, s.phase)
        assertTrue(s.message.isNotBlank())
        s.ready(navigation)
        assertEquals(PartyPhase.Failed, s.phase)
    }

    @Test fun navigationIgnoresOldCallbacks() {
        val s = PartyPageState()
        s.start()
        val old = s.navigation
        s.start()
        s.ready(old)
        s.timeout(old)
        assertEquals(PartyPhase.Loading, s.phase)
        s.ready(s.navigation)
        assertEquals(PartyPhase.Ready, s.phase)
        s.timeout(s.navigation)
        assertEquals(PartyPhase.Ready, s.phase)
    }

    @Test fun rendererFailureAndDisposal() {
        val s = PartyPageState()
        s.rendererFailed()
        assertTrue(s.rendererGone)
        assertEquals(PartyPhase.Failed, s.phase)
        val other = PartyPageState()
        other.dispose()
        other.fail("Late callback")
        other.ready(other.navigation)
        assertEquals(PartyPhase.Loading, other.phase)
    }
}
