# Contribuindo com o Tunebubble

Obrigado pelo interesse! Bugs, ideias e pull requests são bem-vindos.

## Reportar bugs e sugerir ideias

Abra uma [issue](https://github.com/MandeliGui/tunebubble/issues/new/choose) usando
o modelo. Falhas de segurança vão em privado: veja [SECURITY.md](SECURITY.md).

## Rodar o projeto

```bash
sudo apt install python3-gi gir1.2-gtk-4.0 gir1.2-adw-1   # Ubuntu/Debian
git clone https://github.com/SEU-USUARIO/tunebubble.git   # o seu fork
cd tunebubble
python3 -m tunebubble
```

Se já tiver o Tunebubble instalado e aberto, feche-o antes: o app só roda uma cópia por vez.

## Enviar um pull request

1. Faça um **fork** e crie uma branch: `git checkout -b minha-mudanca`
2. Faça a mudança, **pequena e focada em uma coisa só**.
3. Teste rodando o app. Em mudanças visuais, anexe um print ou GIF no PR.
4. Abra o PR para a branch `main` e preencha o modelo.

O CI confere automaticamente se o código compila, se os arquivos de metadados são
válidos e se o `.deb` é gerado. O PR só entra depois de revisado.

## Estilo

- Python legível, seguindo o estilo do código que já existe.
- Textos da interface em português.
- Sem dependências novas sem conversar antes numa issue.

Ao contribuir, você concorda que sua contribuição seja licenciada sob a
[licença MIT](LICENSE) do projeto.
