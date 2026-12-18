package pt.adega.mobile.ui

import androidx.compose.foundation.*
import androidx.compose.foundation.layout.*
import androidx.compose.material3.*
import androidx.compose.runtime.*
import androidx.compose.ui.Modifier
import androidx.compose.ui.unit.dp
import kotlinx.coroutines.*
import okhttp3.*
import okhttp3.MediaType.Companion.toMediaType
import okhttp3.RequestBody.Companion.toRequestBody
import org.json.JSONObject
import pt.adega.mobile.domain.LanAddress
import java.net.*
import java.util.concurrent.TimeUnit

/** Resolve only the transport address. TLS still verifies the public hostname. */
internal class PartyTransport(address: String) {
    private val client = OkHttpClient.Builder().proxy(Proxy.NO_PROXY)
        .dns(object : Dns {
            override fun lookup(hostname: String): List<InetAddress> {
                val ip = LanAddress.parse(address)
                if (hostname != "adega-connect.duckdns.org" || ip == null || ip[0].toInt()==127)
                    throw UnknownHostException()
                return listOf(InetAddress.getByAddress(ip))
            }
        }).retryOnConnectionFailure(false).followRedirects(false)
        .callTimeout(5, TimeUnit.SECONDS).build()

    fun request(op: String, data: JSONObject, auth: String?): JSONObject {
        val req = Request.Builder().url("https://adega-connect.duckdns.org:9445/api/party/$op")
            .header("Origin","https://adega-connect.duckdns.org:9445")
        if (op!="catalog") req.post(data.toString().toRequestBody("application/json".toMediaType()))
        if (auth!=null) req.header("Authorization",auth)
        return client.newCall(req.build()).execute().use {
            if (it.code==403) throw SecurityException()
            if (it.code==404) error("inactive")
            val result=JSONObject(requireNotNull(it.body).string())
            if (!it.isSuccessful) throw IllegalArgumentException(result.optString("message","Pedido recusado."))
            result
        }
    }
}

private fun JSONObject.strings(key:String): List<String> {
    val a=optJSONArray(key) ?: return emptyList()
    return List(a.length()){a.getString(it)}
}

@Composable
internal fun LocalParty(model:AdegaViewModel, address:String, initial:String, owner:String?) {
    val transport by rememberUpdatedState(remember(address) { PartyTransport(address) })
    val scope=rememberCoroutineScope()
    var ticket by remember { mutableStateOf<String?>(null) }
    var catalog by remember { mutableStateOf<JSONObject?>(null) }
    var state by remember { mutableStateOf<JSONObject?>(null) }
    var busy by remember { mutableStateOf(false) }
    var message by remember { mutableStateOf("A ligar ao Acer…") }
    var denied by remember { mutableStateOf(false) }
    var pin by remember { mutableStateOf(initial) }
    var name by remember { mutableStateOf("") }

    suspend fun send(op:String, body:JSONObject=JSONObject()) {
        if (busy && (op=="state" || body.optString("command")=="state")) return
        while (busy) delay(25)
        if (denied || !model.foreground || owner!=null && owner!=model.partyOwner()) return
        busy=true
        try {
            val auth=if(op=="host") "Bearer $owner" else ticket?.let{"Party $it"}
            val selected = transport
            val res=withContext(Dispatchers.IO){selected.request(op,body,auth)}
            if (op=="join" && !res.has("token") || op!="catalog" && op!="join" && !res.has("phase")) {
                message="Resposta do jogo inválida."
                return
            }
            when(op){
                "catalog" -> catalog=res
                "join" -> {ticket=res.getString("token");state=res.getJSONObject("state")}
                else -> state=res
            }
            if (message.startsWith("A ligar") || message.startsWith("Certificado") || message.startsWith("Ativa") || message.startsWith("Sem ligação") || body.optString("command")!="state" && op!="state") message=""
        } catch(e:CancellationException){throw e}
        catch(e:SecurityException){
            state=null;ticket=null;denied=owner!=null
            message=if(denied) "Sessão sem autorização. Volta a iniciar sessão." else "A sala fechou. Entra novamente."
        } catch(e:javax.net.ssl.SSLException){message="Certificado público inválido. Confirma a data e o servidor."}
        catch(e:IllegalArgumentException){message=e.message ?: "Pedido inválido."}
        catch(e:Exception){message=if(e.message=="inactive") "Ativa o After Hours no Acer." else "Sem ligação ao jogo. Confirma o Wi-Fi e a porta 9445."}
        finally {busy=false}
    }
    LaunchedEffect(Unit){
        while(isActive && !denied){
            if (!model.foreground) { delay(500);continue }
            when {
                catalog==null -> send("catalog")
                owner!=null -> send("host",JSONObject().put("command","state"))
                ticket!=null -> send("state")
            }
            delay(if(message.isNotEmpty()) 2400L else 900L)
        }
    }
    val s=state
    val c=catalog
    Column(Modifier.fillMaxSize().verticalScroll(rememberScrollState()),verticalArrangement=Arrangement.spacedBy(10.dp)){
        Text(if(owner!=null)"Anfitrião" else "Jogador", style=MaterialTheme.typography.titleLarge)
        if(message.isNotBlank()) Text(message)
        if(c==null || denied) return@Column
        if(s==null && owner==null){
            OutlinedTextField(pin,{pin=it.filter(Char::isDigit).take(6)},label={Text("PIN")})
            OutlinedTextField(name,{name=it.take(18)},label={Text("Alcunha")})
            val avatar=selector("Mascote",c.strings("avatars"))
            Primary("Entrar",!busy && pin.length==6 && name.isNotBlank()){
                scope.launch{send("join",JSONObject().put("pin",pin).put("name",name).put("avatar",avatar))}
            }
            return@Column
        }
        if(s==null){Text("A verificar a sala…");return@Column}
        val phase=s.getString("phase")
        val games=c.getJSONObject("games")
        fun act(cmd:String, data:JSONObject=JSONObject()){
            data.put("command",cmd).put("room",s.opt("room")).put("step",s.opt("step")).put("proposal",s.opt("proposal"))
            scope.launch{send("host",data)}
        }
        if (phase=="lobby"){
            val roster=s.getJSONArray("players")
            Text(List(roster.length()){roster.getJSONObject(it).getString("name")}.joinToString(" · "))
        }
        if(s.has("proposal")){
            val d=s.getJSONObject("proposalData")
            val action=mapOf("next" to "Avançar","close" to "Fechar sala","accept" to "Atribuir pontos","skip" to "Saltar")
            Text("Pedido da televisão")
            Text(action[d.getString("command")] ?: listOf(games.optString(d.optString("game")),d.optInt("rounds").toString()+" rondas",d.optString("category"),d.optString("difficulty"),if(d.optBoolean("teams"))"Equipas" else "Individual").joinToString(" · "))
            Primary("Confirmar",true){act("approve")}
            TextButton({act("reject")}){Text("Recusar")}
        } else if(phase=="idle"){
            val ids=games.keys().asSequence().toList()
            val game=ids[selector("Jogo",ids.map{games.getString(it)})]
            val rounds=listOf("1","3","5","8","12")
            val n=rounds[selector("Rondas",rounds)]
            val category=listOf("Todas")+c.strings("categories")
            val cat=category[selector("Categoria",category)]
            val levels=listOf("Todas","Fácil","Médio","Difícil")
            val diff=levels[selector("Dificuldade",levels)]
            val team=selector("Modo",listOf("Individual","Equipas"))
            Primary("Abrir sala",true){act("create",JSONObject().put("game",game).put("rounds",n.toInt()).put("teams",team==1).put("category",cat).put("difficulty",diff))}
        } else {
            Text(s.optString("title")+" · "+s.getJSONArray("players").length()+" à mesa")
            if(s.has("pin")) Text("PIN "+s.getString("pin"))
            if(s.optDouble("end",0.0)>0) Text(kotlin.math.ceil(s.getDouble("end")-s.getDouble("now")).toInt().toString()+" s")
            for(k in listOf("actor","prompt")) if(s.has(k)) Text(s.getString(k))
            s.strings("roles").forEach{Text(it)}
            s.optJSONObject("result")?.let{Text(it.optString("title"));Text(it.optString("note"))}
            s.optJSONArray("ranking")?.let{a->repeat(a.length()){val p=a.getJSONObject(it);Text(p.getString("name")+" · "+p.getInt("score")+" pts")}}
            if(owner!=null){
                if(phase=="judge") Primary("Conseguiram",true){act("accept")}
                if(phase!="podium") Primary(if(phase=="lobby")"Começar" else "Avançar",true){act("next")}
                if(phase !in listOf("lobby","result","podium")) TextButton({act("skip")}){Text("Saltar")}
                var confirmClose by remember { mutableStateOf(false) }
                if (confirmClose) {
                    Primary("Sim, terminar para todos",true){act("close")}
                    TextButton({confirmClose=false}){Text("Continuar a jogar")}
                } else TextButton({confirmClose=true}){Text("Fechar sala")}
            } else key(s.getInt("step")){
                if(s.has("secret")){
                    var reveal by remember {mutableStateOf(false)}
                    LaunchedEffect(reveal,model.foreground){if(model.foreground)delay(3000);reveal=false}
                    TextButton({reveal=true}){Text(if(reveal)s.getString("secret") else "Ver em privado")}
                }
                if(s.optBoolean("submitted")) Text("Resposta recebida.")
                else if(s.optBoolean("canAnswer")){
                    fun answer(v:Any){scope.launch{send("answer",JSONObject().put("room",s.getString("room")).put("step",s.getInt("step")).put("value",v))}}
                    val opts=s.strings("options")
                    when {
                        phase=="write" || s.optString("kind")=="estimate" -> {
                            var v by remember{mutableStateOf("")}
                            OutlinedTextField(v,{v=it.take(90)})
                            Primary("Enviar",v.isNotBlank()){if(phase=="write")answer(v) else v.toIntOrNull()?.let{answer(it)}}
                        }
                        s.optString("kind")=="order" -> {
                            val order=remember{mutableStateListOf<Int>()}
                            opts.forEachIndexed{i,o->TextButton({order.add(i)},enabled=i !in order){Text(o+" "+(order.indexOf(i)+1))}}
                            TextButton({order.clear()}){Text("Recomeçar")}
                            Primary("Confirmar",order.size==opts.size){answer(org.json.JSONArray(order))}
                        }
                        else -> opts.forEachIndexed{i,o->if(i.toString() !in s.strings("excluded")) Primary(o,true){answer(i)}}
                    }
                    TextButton({answer("Passo")}){Text("Prefiro passar")}
                } else Text("Acompanha a televisão.")
            }
        }
    }
}

@Composable
private fun selector(title:String,labels:List<String>):Int {
    var index by remember{mutableIntStateOf(0)}
    var open by remember{mutableStateOf(false)}
    Box {
        OutlinedButton({open=true}){Text("$title · "+labels[index])}
        DropdownMenu(open,{open=false}){
            labels.forEachIndexed{i,label->DropdownMenuItem(text={Text(label)},onClick={index=i;open=false})}
        }
    }
    return index
}
