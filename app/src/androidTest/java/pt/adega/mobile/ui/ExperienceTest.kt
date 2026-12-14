package pt.adega.mobile.ui

import android.app.Application
import androidx.compose.foundation.layout.Column
import androidx.compose.ui.test.*
import androidx.compose.ui.test.junit4.createComposeRule
import androidx.test.core.app.ApplicationProvider
import org.json.JSONObject
import org.junit.Rule
import org.junit.Test
import pt.adega.mobile.ui.theme.AdegaTheme

class ExperienceTest {
    @get:Rule val compose = createComposeRule()

    @Test
    fun guestFormSurvivesRecompositionButClearsOnExit() {
        val model = AdegaViewModel(ApplicationProvider.getApplicationContext<Application>())
        val instance = androidx.compose.runtime.mutableIntStateOf(0)
        compose.setContent {
            AdegaTheme { androidx.compose.runtime.key(instance.intValue) { AdegaScreen(model) } }
        }
        compose.onNodeWithText("Entrar como convidado").performScrollTo().performClick()
        compose.onNodeWithText("O teu nome").performTextInput("Teste")
        compose.runOnIdle { instance.intValue++ }
        compose.onNodeWithText("Teste").assertExists()
        compose.onNodeWithText("Sair").performScrollTo().performClick()
        compose.onNodeWithText("Entrar como convidado").performScrollTo().performClick()
        compose.onNodeWithText("Pedir acesso").assertIsNotEnabled()
    }

    @Test
    fun guestAndHostEntryAreSeparate() {
        val model = AdegaViewModel(ApplicationProvider.getApplicationContext<Application>())
        compose.setContent { AdegaTheme { AdegaScreen(model) } }
        compose.onNodeWithText("Palavra-passe").assertDoesNotExist()
        compose.onNodeWithText("Acesso do anfitrião").performScrollTo().performClick()
        compose.onNodeWithText("Palavra-passe").assertExists()
        compose.onNodeWithText("Voltar").performScrollTo().performClick()
        compose.onNodeWithText("Entrar como convidado").performScrollTo().performClick()
        compose.onNodeWithText("Pedir acesso").assertIsNotEnabled()
        compose.onNodeWithText("O teu nome").performTextInput("Teste")
        compose.onNodeWithText("Pedir acesso").assertIsEnabled()
    }

    @Test
    fun guestCannotRemoveOrVoteTwice() {
        val data =
            JSONObject(
                """{"gathering":{"id":"g","party_mode":true},"permissions":["VOTE_MUSIC"],
            "music":[{"id":"m","title":"Teste","voted":1,"votes":1}]}"""
            )
        compose.setContent {
            AdegaTheme {
                Column {
                    MusicPanel(data, false, { _, _ -> error("send") }, { _, _ -> error("search") })
                }
            }
        }
        compose.onNodeWithText("Votaste").assertExists()
        compose.onNodeWithText("Votar").assertDoesNotExist()
        compose.onNodeWithText("Música ou artista").assertDoesNotExist()
        compose.onNodeWithContentDescription("Remover Teste").assertDoesNotExist()
    }

    @Test
    fun explicitSearchAndExistingSuggestion() {
        val data =
            JSONObject(
                """{"gathering":{"id":"g","party_mode":true},"permissions":["SUGGEST_MUSIC"],
            "music":[{"id":"m","title":"Luz","artist":"Teste","voted":0,"votes":1}]}"""
            )
        var requests = 0
        compose.setContent {
            AdegaTheme {
                Column {
                    MusicPanel(
                        data,
                        false,
                        { _, _ -> error("unexpected suggestion") },
                        { payload, reply ->
                            requests++
                            check(payload.getString("query") == "Luz")
                            reply(
                                JSONObject(
                                    """{"results":[{"id":"r","title":"Luz","artist":"Teste"}]}"""
                                )
                            )
                        },
                    )
                }
            }
        }
        compose.onNodeWithText("Música ou artista").performTextInput("Luz")
        compose.runOnIdle { check(requests == 0) }
        compose.onNodeWithContentDescription("Pesquisar no MusicBrainz").performClick()
        compose.onNodeWithContentDescription("Já está na lista").assertExists()
        compose.runOnIdle { check(requests == 1) }
    }
}
