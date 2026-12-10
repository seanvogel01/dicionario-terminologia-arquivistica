package io.github.seanvogelcloud.terminologia

import android.annotation.SuppressLint
import android.content.ActivityNotFoundException
import android.content.Intent
import android.graphics.Color
import android.os.Bundle
import android.view.View
import android.webkit.RenderProcessGoneDetail
import android.webkit.WebResourceRequest
import android.webkit.WebResourceResponse
import android.webkit.WebView
import android.webkit.WebViewClient
import android.widget.Toast
import androidx.activity.ComponentActivity
import androidx.activity.OnBackPressedCallback
import androidx.activity.SystemBarStyle
import androidx.activity.enableEdgeToEdge
import androidx.core.view.ViewCompat
import androidx.core.view.WindowInsetsCompat
import androidx.webkit.WebViewAssetLoader

/**
 * Tela única do app. Mostra o dicionário, que vai guardado dentro do próprio app
 * (pasta assets/www, copiada da raiz do repositório na compilação) e por isso abre sem internet.
 */
class MainActivity : ComponentActivity() {

    private lateinit var web: WebView
    private var telaPerdida = false

    @SuppressLint("SetJavaScriptEnabled")
    override fun onCreate(savedInstanceState: Bundle?) {
        // A barra do topo do app é azul-marinho no tema claro e no escuro: ícones da barra de status sempre claros.
        enableEdgeToEdge(statusBarStyle = SystemBarStyle.dark(Color.TRANSPARENT))
        super.onCreate(savedInstanceState)
        setContentView(R.layout.tela_principal)

        val faixaTopo = findViewById<View>(R.id.faixa_topo)
        val faixaBase = findViewById<View>(R.id.faixa_base)
        web = findViewById(R.id.web)

        // O conteúdo fica entre a barra de status e a barra de navegação (ou o teclado, quando aberto).
        ViewCompat.setOnApplyWindowInsetsListener(findViewById(R.id.raiz)) { raiz, insets ->
            val barras = insets.getInsets(
                WindowInsetsCompat.Type.systemBars() or WindowInsetsCompat.Type.displayCutout()
            )
            val teclado = insets.getInsets(WindowInsetsCompat.Type.ime())
            faixaTopo.layoutParams = faixaTopo.layoutParams.apply { height = barras.top }
            faixaBase.layoutParams = faixaBase.layoutParams.apply { height = maxOf(barras.bottom, teclado.bottom) }
            raiz.setPadding(barras.left, 0, barras.right, 0)
            WindowInsetsCompat.CONSUMED
        }

        // Os arquivos do app são servidos por um endereço interno (https), sem sair do aparelho.
        val arquivos = WebViewAssetLoader.Builder()
            .addPathHandler("/assets/", WebViewAssetLoader.AssetsPathHandler(this))
            .build()

        web.setBackgroundColor(getColor(R.color.fundo))
        web.settings.apply {
            javaScriptEnabled = true
            domStorageEnabled = true            // rascunho da sugestão
            allowFileAccess = false
            allowContentAccess = false
            userAgentString = "$userAgentString $MARCA_DO_APP"   // o conteúdo reconhece que está dentro do app
        }
        web.webViewClient = object : WebViewClient() {
            override fun shouldInterceptRequest(view: WebView, request: WebResourceRequest): WebResourceResponse? =
                arquivos.shouldInterceptRequest(request.url)

            // Endereços de fora (GitHub, para enviar e acompanhar sugestões) abrem no navegador do aparelho.
            override fun shouldOverrideUrlLoading(view: WebView, request: WebResourceRequest): Boolean {
                if (request.url.host == ENDERECO_INTERNO) return false
                try {
                    startActivity(Intent(Intent.ACTION_VIEW, request.url))
                } catch (_: ActivityNotFoundException) {
                    Toast.makeText(this@MainActivity, "Não há navegador no aparelho para abrir este endereço.", Toast.LENGTH_LONG).show()
                }
                return true
            }

            // Se o sistema encerrar a parte que desenha a tela (falta de memória, por exemplo), a tela é refeita
            // em vez de o app fechar.
            override fun onRenderProcessGone(view: WebView, detail: RenderProcessGoneDetail): Boolean {
                telaPerdida = true
                recreate()
                return true
            }
        }

        // Botão Voltar do Android: primeiro volta dentro do app; na tela inicial, sai.
        onBackPressedDispatcher.addCallback(this, object : OnBackPressedCallback(true) {
            override fun handleOnBackPressed() {
                web.evaluateJavascript("(window.appVoltar && window.appVoltar()) === true") { voltou ->
                    if (voltou != "true") finish()
                }
            }
        })

        if (savedInstanceState == null || web.restoreState(savedInstanceState) == null) {
            web.loadUrl(INICIO)
        }
    }

    override fun onSaveInstanceState(outState: Bundle) {
        super.onSaveInstanceState(outState)
        if (!telaPerdida) web.saveState(outState)
    }

    private companion object {
        const val ENDERECO_INTERNO = WebViewAssetLoader.DEFAULT_DOMAIN
        const val INICIO = "https://$ENDERECO_INTERNO/assets/www/index.html"
        const val MARCA_DO_APP = "DTA-App/0.6.14"
    }
}
