import click
import csv
import os
from datetime import datetime
from rich.console import Console
from rich.table import Table
from rich.prompt import Prompt

console = Console()
ficheiro = 'expenses.csv'
categorias = ["Food", "Transport", "Housing", "Health", "Others"]

def carregar():
    """Carrega as despesas do ficheiro CSV."""
    if not os.path.exists(ficheiro) or os.stat(ficheiro).st_size == 0:
        return []
    with open(ficheiro, mode='r', encoding='utf-8') as f:
        return list(csv.DictReader(f))

def salvar(dados):
    """Salva a lista de despesas no ficheiro CSV."""
    campos = ['ID', 'Date', 'Description', 'Amount', 'Category']
    with open(ficheiro, mode='w', newline='', encoding='utf-8') as f:
        escritor = csv.DictWriter(f, fieldnames=campos)
        escritor.writeheader()
        escritor.writerows(dados)

def validardata(texto):
    """Valida se a data está no formato DD/MM/YYYY."""
    try:
        datetime.strptime(texto, '%d/%m/%Y')
        return True
    except ValueError:
        return False

def validarmesano(texto):
    """Valida se o mês/ano está no formato MM/YYYY."""
    try:
        datetime.strptime(texto, '%m/%Y')
        return True
    except ValueError:
        return False

def pegarcategoria(atual=""):
    """Exibe e coleta a categoria selecionada pelo utilizador."""
    console.print("\nEscolha a categoria:")
    tabela = Table(show_lines=True)
    tabela.add_column("Categorias")
    
    for indice, cat in enumerate(categorias, 1):
        tabela.add_row(f"{indice}. {cat}")
        
    console.print(tabela)
    
    valida = atual in categorias
    mensagem = "Digite o número correspondente"
    
    if atual and valida:
        mensagem = f"Categoria atual: {atual}. {mensagem} ou pressione Enter para manter"
    elif atual and not valida:
        console.print(f"[bold yellow]Aviso: A categoria antiga '{atual}' é inválida no novo sistema.[/]")
        mensagem = f"{mensagem} para atualizar obrigatoriamente"
        
    while True:
        escolha = Prompt.ask(mensagem, default="")
        
        if atual and valida and escolha == "":
            return atual
            
        if escolha.isdigit():
            numero = int(escolha)
            if 1 <= numero <= len(categorias):
                return categorias[numero - 1]
                
        console.print("[bold red]Opção inválida![/]")

@click.group()
def cli():
    """Rastreador de Gastos - Faça a gestão das suas finanças pelo terminal."""
    pass

@cli.command()
def add():
    """Adicionar uma nova despesa."""
    data = Prompt.ask("Digite a data (DD/MM/YYYY)")
    while not validardata(data):
        console.print("[bold red]Formato de data incorreto![/]")
        data = Prompt.ask("Digite a data (DD/MM/YYYY)")
    
    descricao = Prompt.ask("Digite a descrição")
    
    while True:
        valor = Prompt.ask("Digite o valor")
        try:
            num = float(valor)
            if num > 0:
                valor = f"{num:.2f}"
                break
            else:
                console.print("[bold red]Valor inválido! Digite um número positivo.[/]")
        except ValueError:
            console.print("[bold red]Valor inválido! Digite um número positivo.[/]")
            
    categoria = pegarcategoria()
    dados = carregar()
    
    maior = 0
    for item in dados:
        idatual = int(item['ID'])
        if idatual > maior:
            maior = idatual
            
    novoid = str(maior + 1)
    
    dados.append({
        'ID': novoid,
        'Date': data,
        'Description': descricao,
        'Amount': valor,
        'Category': categoria
    })
    
    salvar(dados)
    console.print(f"\n[bold green]Despesa com ID {novoid} adicionada com sucesso![/]")

@cli.command()
@click.argument('codigo')
def edit(codigo):
    """Editar uma despesa existente."""
    dados = carregar()
    alvo = None
    
    for item in dados:
        if item['ID'] == codigo:
            alvo = item
            break
            
    if not alvo:
        console.print("[bold red]Nenhuma despesa encontrada com o ID fornecido.[/]")
        return

    console.print(f"\n[bold yellow]A editar a despesa com ID: {codigo}[/]")
    
    novadata = Prompt.ask(f"Data atual: {alvo['Date']}. Digite a nova data (DD/MM/YYYY) ou pressione Enter para manter", default="")
    if novadata:
        while not validardata(novadata):
            console.print("[bold red]Formato de data incorreto![/]")
            novadata = Prompt.ask("Digite a nova data (DD/MM/YYYY)", default="")
            if not novadata:
                break
        if novadata:
            alvo['Date'] = novadata
            
    novadesc = Prompt.ask(f"Descrição atual: {alvo['Description']}. Digite a nova descrição ou pressione Enter para manter", default="")
    if novadesc:
        alvo['Description'] = novadesc
        
    novovalor = Prompt.ask(f"Valor atual: {alvo['Amount']}. Digite o novo valor ou pressione Enter para manter", default="")
    if novovalor:
        while True:
            try:
                num = float(novovalor)
                if num > 0:
                    alvo['Amount'] = f"{num:.2f}"
                    break
                else:
                    console.print("[bold red]Valor inválido! Digite um número positivo.[/]")
                    novovalor = Prompt.ask("Digite o novo valor ou pressione Enter para manter", default="")
                    if not novovalor:
                        break
            except ValueError:
                console.print("[bold red]Valor inválido! Digite um número positivo.[/]")
                novovalor = Prompt.ask("Digite o novo valor ou pressione Enter para manter", default="")
                if not novovalor:
                    break
                    
    alvo['Category'] = pegarcategoria(alvo['Category'])
        
    salvar(dados)
    console.print("[bold green]Despesa editada com sucesso![/]")

@cli.command()
@click.argument('codigo')
def delete(codigo):
    """Apagar uma despesa existente."""
    dados = carregar()
    tamanho = len(dados)
    filtrados = [item for item in dados if item['ID'] != codigo]
    
    if len(filtrados) == tamanho:
        console.print("[bold red]Nenhuma despesa encontrada com o ID fornecido.[/]")
    else:
        salvar(filtrados)
        console.print(f"[bold green]Despesa com ID {codigo} removida com sucesso![/]")

@cli.command(name="list")
@click.option('--category', 'categoria', help="Filtra as despesas por categoria.")
@click.option('--month-year', 'mesano', help="Filtra as despesas de um mês/ano específico (formato MM/YYYY).")
def listar(categoria, mesano):
    """Listar todas as despesas registadas."""
    dados = carregar()
    
    if categoria:
        categoriasvalidas = [cat.lower() for cat in categorias]
        if categoria.lower() not in categoriasvalidas:
            console.print(f"[bold red]Categoria '{categoria}' inválida! As opções são: {', '.join(categorias)}[/]")
            return
        dados = [item for item in dados if item['Category'].lower() == categoria.lower()]
        
    if mesano:
        if not validarmesano(mesano):
            console.print("[bold red]Formato inválido! Use o formato MM/YYYY.[/]")
            return
        dados = [item for item in dados if item['Date'][3:] == mesano]
        
    tabela = Table(title="Lista de Despesas", show_lines=True)
    tabela.add_column("ID")
    tabela.add_column("Data")
    tabela.add_column("Descrição")
    tabela.add_column("Valor (R$)", justify="right")
    tabela.add_column("Categoria")
    
    total = 0.0
    for item in dados:
        valor = float(item['Amount'])
        tabela.add_row(item['ID'], item['Date'], item['Description'], f"{valor:.2f}", item['Category'])
        total += valor
        
    tabela.add_section()
    tabela.add_row("Total", "", "", f"{total:.2f}", "")
    
    console.print(tabela)

@cli.command()
@click.argument('mesano')
def resume(mesano):
    """Exibir o resumo financeiro mensal."""
    if not validarmesano(mesano):
        console.print("[bold red]Formato inválido! Use o formato MM/YYYY.[/]")
        return
        
    dados = carregar()
    filtrados = [item for item in dados if item['Date'][3:] == mesano]
    
    somas = {}
    totalgeral = 0.0
    for item in filtrados:
        valor = float(item['Amount'])
        cat = item['Category']
        if cat in somas:
            somas[cat] += valor
        else:
            somas[cat] = valor
        totalgeral += valor
        
    tabela = Table(title=f"Resumo Financeiro: {mesano}", show_lines=True)
    tabela.add_column("Categoria")
    tabela.add_column("Valor (R$)", justify="right")
    tabela.add_column("Percentual", justify="right")
    
    if totalgeral == 0:
        console.print(f"[yellow]Nenhum dado encontrado para {mesano}[/]")
        return
        
    for cat, soma in somas.items():
        perc = (soma / totalgeral) * 100
        tabela.add_row(cat, f"{soma:.2f}", f"{perc:.1f}%")
        
    tabela.add_section()
    tabela.add_row("Total Geral", f"{totalgeral:.2f}", "100.0%")
    
    console.print(tabela)

if __name__ == '__main__':
    cli()