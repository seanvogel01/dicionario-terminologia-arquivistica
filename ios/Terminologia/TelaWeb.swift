import SwiftUI
import UIKit
import WebKit

/// Mostra o conteúdo do app (as mesmas telas e dados do site), que vai dentro do pacote do app
/// e por isso abre sem internet.
struct TelaWeb: UIViewRepresentable {

    func makeCoordinator() -> Navegacao { Navegacao() }

    func makeUIView(context: Context) -> WKWebView {
        let configuracao = WKWebViewConfiguration()
        configuracao.setURLSchemeHandler(Conteudo(), forURLScheme: Conteudo.esquema)
        // o conteúdo reconhece que está dentro do app por esta marca
        configuracao.applicationNameForUserAgent = "DTA-App/0.6.14"

        let web = WKWebView(frame: .zero, configuration: configuracao)
        web.navigationDelegate = context.coordinator
        web.uiDelegate = context.coordinator
        // o próprio conteúdo cuida das áreas do relógio e da barra inferior do iPhone
        web.scrollView.contentInsetAdjustmentBehavior = .never
        web.isOpaque = false
        web.backgroundColor = UIColor(named: "Marca")
        web.allowsLinkPreview = false
        web.load(URLRequest(url: Conteudo.inicio))
        return web
    }

    func updateUIView(_ web: WKWebView, context: Context) {}
}

/// Entrega ao WebView os arquivos guardados no app, por um endereço interno (dta://app/...).
final class Conteudo: NSObject, WKURLSchemeHandler {

    static let esquema = "dta"
    static let inicio = URL(string: "dta://app/index.html")!

    /// Só estes arquivos e pastas do pacote podem ser lidos pelo conteúdo.
    private static let permitidos = ["index.html", "manifest.webmanifest", "data/", "icons/"]

    private static let tipos = [
        "html": "text/html; charset=utf-8",
        "json": "application/json; charset=utf-8",
        "webmanifest": "application/manifest+json; charset=utf-8",
        "png": "image/png",
    ]

    func webView(_ webView: WKWebView, start tarefa: WKURLSchemeTask) {
        guard let url = tarefa.request.url else {
            tarefa.didFailWithError(URLError(.badURL))
            return
        }
        var caminho = url.path
        while caminho.hasPrefix("/") { caminho.removeFirst() }
        if caminho.isEmpty { caminho = "index.html" }

        let liberado = !caminho.contains("..") && Conteudo.permitidos.contains { p in
            p.hasSuffix("/") ? caminho.hasPrefix(p) : caminho == p
        }
        guard liberado,
              let pasta = Bundle.main.resourceURL,
              let dados = try? Data(contentsOf: pasta.appendingPathComponent(caminho)) else {
            responder(tarefa, url: url, codigo: 404, tipo: "text/plain; charset=utf-8", dados: Data())
            return
        }
        let extensao = (caminho as NSString).pathExtension.lowercased()
        responder(tarefa, url: url, codigo: 200,
                  tipo: Conteudo.tipos[extensao] ?? "application/octet-stream", dados: dados)
    }

    func webView(_ webView: WKWebView, stop tarefa: WKURLSchemeTask) {}

    private func responder(_ tarefa: WKURLSchemeTask, url: URL, codigo: Int, tipo: String, dados: Data) {
        let cabecalhos = [
            "Content-Type": tipo,
            "Content-Length": String(dados.count),
            "Cache-Control": "no-cache",
        ]
        guard let resposta = HTTPURLResponse(url: url, statusCode: codigo, httpVersion: "HTTP/1.1",
                                             headerFields: cabecalhos) else {
            tarefa.didFailWithError(URLError(.cannotParseResponse))
            return
        }
        tarefa.didReceive(resposta)
        tarefa.didReceive(dados)
        tarefa.didFinish()
    }
}

/// Endereços de fora (GitHub, para enviar e acompanhar sugestões) abrem no navegador do iPhone.
final class Navegacao: NSObject, WKNavigationDelegate, WKUIDelegate {

    func webView(_ webView: WKWebView, decidePolicyFor acao: WKNavigationAction,
                 decisionHandler: @escaping (WKNavigationActionPolicy) -> Void) {
        guard let url = acao.request.url else {
            decisionHandler(.cancel)
            return
        }
        if url.scheme == Conteudo.esquema || url.scheme == "about" {
            decisionHandler(.allow)
            return
        }
        UIApplication.shared.open(url)
        decisionHandler(.cancel)
    }

    func webView(_ webView: WKWebView, createWebViewWith configuration: WKWebViewConfiguration,
                 for acao: WKNavigationAction, windowFeatures: WKWindowFeatures) -> WKWebView? {
        if let url = acao.request.url, url.scheme != Conteudo.esquema {
            UIApplication.shared.open(url)
        }
        return nil
    }

    /// Se o iOS encerrar a parte que desenha a página (falta de memória, por exemplo), a página é recarregada
    /// em vez de a tela ficar em branco.
    func webViewWebContentProcessDidTerminate(_ webView: WKWebView) {
        webView.reload()
    }
}
