# AutoCliper

Aplicativo para Windows que baixa trechos de vídeos do YouTube em MP4 ou MP3.

## Abrir

Abra `AutoCliper.exe` na pasta da distribuição. Mantenha a pasta `_internal` ao lado do executável. A compilação padrão gera a pasta `dist\AutoCliper`.

1. Cole o link do vídeo. Quando o título e a miniatura aparecerem, clique em **Próximo**.
2. Informe o início e o fim do corte em `HH:MM:SS`. O primeiro clique no início limpa o valor padrão, e um fim acima da duração é ajustado ao máximo. Os dois-pontos entram durante a digitação. **Próximo** fica disponível quando a prévia carregar.
3. Escolha a pasta, dê um nome ao arquivo, selecione o formato e clique em **Baixar**. O aplicativo mostra o caminho do clipe salvo na tela inicial.

A prévia baixa a mídia de origem em uma pasta temporária e a reutiliza na exportação. Vídeos longos podem demorar mais para carregar. O aplicativo aceita links de vídeos e Shorts com duração disponível.

## Desenvolvimento

Use Python 3.11 ou posterior no Windows. Os executáveis auxiliares x64 ficam em `tools-bin`. As fontes são as distribuições do [yt-dlp](https://github.com/yt-dlp/yt-dlp/releases), do [Deno](https://github.com/denoland/deno/releases) e do [FFmpeg e FFprobe](https://github.com/yt-dlp/FFmpeg-Builds/releases/tag/latest).

```powershell
python -m venv .venv
.\.venv\Scripts\python.exe -m pip install -e ".[dev]"
.\.venv\Scripts\python.exe -m autocliper
```

```powershell
.\.venv\Scripts\python.exe -m pytest
.\.venv\Scripts\python.exe -m PyInstaller --noconfirm AutoCliper.spec
```

Os detalhes de falhas ficam no arquivo `%LOCALAPPDATA%\AutoCliper\autocliper.log`.
