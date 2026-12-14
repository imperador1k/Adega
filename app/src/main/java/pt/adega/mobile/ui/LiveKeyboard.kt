package pt.adega.mobile.ui

import androidx.compose.foundation.layout.*
import androidx.compose.foundation.rememberScrollState
import androidx.compose.foundation.shape.RoundedCornerShape
import androidx.compose.foundation.text.KeyboardActions
import androidx.compose.foundation.text.KeyboardOptions
import androidx.compose.foundation.verticalScroll
import androidx.compose.material3.*
import androidx.compose.runtime.*
import androidx.compose.ui.Alignment
import androidx.compose.ui.Modifier
import androidx.compose.ui.focus.FocusRequester
import androidx.compose.ui.focus.focusRequester
import androidx.compose.ui.platform.LocalSoftwareKeyboardController
import androidx.compose.ui.text.TextRange
import androidx.compose.ui.text.input.ImeAction
import androidx.compose.ui.text.input.KeyboardType
import androidx.compose.ui.text.input.TextFieldValue
import androidx.compose.ui.unit.dp
import androidx.compose.ui.window.Dialog
import kotlinx.coroutines.delay
import pt.adega.mobile.domain.LiveKeyboardSync
import pt.adega.mobile.domain.MobileState
import pt.adega.mobile.ui.theme.*

@OptIn(androidx.compose.ui.ExperimentalComposeUiApi::class)
@Composable
internal fun LiveKeyboard(state: MobileState, model: AdegaViewModel, onClose: () -> Unit) {
    var field by remember { mutableStateOf(TextFieldValue("")) }
    val sync = remember { LiveKeyboardSync() }
    var problem by remember { mutableStateOf("") }
    var editorEpoch by remember { mutableStateOf(0) }
    val activeEpoch = editorEpoch
    val focus = remember(activeEpoch) { FocusRequester() }
    fun restoreField() {
        field = TextFieldValue(sync.text, TextRange(sync.text.length))
    }
    fun update(next: TextFieldValue) {
        if (activeEpoch != editorEpoch) return
        // Enviar também texto em composição. Manter a seleção e composição do IME
        // evita reiniciar a ligação do teclado a cada carácter.
        if (sync.replace(next.text, model::liveInput)) {
            field = next
            problem = ""
        } else {
            restoreField()
            problem = "Texto não aceite ou fila cheia. Tenta novamente."
        }
    }
    fun enter() {
        if (activeEpoch != editorEpoch) return
        if (sync.enter(field.text, model::liveInput)) {
            field = TextFieldValue("")
            problem = ""
            // Reiniciar o editor após Enter para que uma composição antiga não
            // volte a inserir a palavra anterior. Ignorar callbacks do editor antigo.
            editorEpoch++
        } else problem = "Enter não aceite. Aguarda e tenta novamente."
    }
    fun backspace() {
        if (activeEpoch != editorEpoch) return
        if (sync.backspace(model::liveInput)) {
            restoreField()
            problem = ""
        } else problem = "Não foi possível apagar. Tenta novamente."
    }
    Dialog(onDismissRequest = onClose) {
        val keyboard = LocalSoftwareKeyboardController.current
        Surface(shape = RoundedCornerShape(20.dp), color = Panel) {
            Column(
                Modifier.verticalScroll(rememberScrollState()).padding(16.dp),
                verticalArrangement = Arrangement.spacedBy(10.dp),
            ) {
                Heading("Teclado remoto")
                Text(
                    "O texto é enviado enquanto escreves.",
                    color = Soft,
                    style = MaterialTheme.typography.bodySmall,
                )
                key(activeEpoch) {
                    OutlinedTextField(
                        value = field,
                        onValueChange = { update(it) },
                        label = { Text("Escrever") },
                        singleLine = true,
                        keyboardOptions =
                            KeyboardOptions(
                                keyboardType = KeyboardType.Text,
                                autoCorrectEnabled = false,
                                imeAction = ImeAction.Done,
                            ),
                        keyboardActions = KeyboardActions(onDone = { enter() }),
                        modifier = Modifier.fillMaxWidth().focusRequester(focus),
                    )
                }
                if (problem.isNotEmpty()) Text(problem, color = MaterialTheme.colorScheme.error)
                if (state.error) Message(state)
                Row(Modifier.fillMaxWidth(), horizontalArrangement = Arrangement.spacedBy(6.dp)) {
                    OutlinedButton(
                        onClick = { backspace() },
                        contentPadding = PaddingValues(4.dp),
                        modifier = Modifier.weight(1f),
                    ) {
                        Text("Apagar")
                    }
                    Button(
                        onClick = { enter() },
                        contentPadding = PaddingValues(4.dp),
                        modifier = Modifier.weight(1f),
                        enabled = state.canTrackPointer,
                    ) {
                        Text("Enter")
                    }
                }
                Text(
                    "Não introduzas palavras-passe. O campo não reflete o texto já existente no Acer.",
                    color = Soft,
                    style = MaterialTheme.typography.labelSmall,
                )
                TextButton(
                    onClick = {
                        keyboard?.hide()
                        onClose()
                    },
                    modifier = Modifier.align(Alignment.End),
                ) {
                    Text("Fechar")
                }
            }
        }
        LaunchedEffect(activeEpoch) {
            focus.requestFocus()
            delay(150)
            keyboard?.show()
        }
    }
}
