import { Component, OnInit, ViewChild, ElementRef, AfterViewChecked } from '@angular/core';
import { CommonModule } from '@angular/common'; 
import { FormsModule } from '@angular/forms';
import { ApiService, ProblemSolution } from '../../services/api.service';

interface Message {
  text: string;
  isUser: boolean;
}

@Component({
  selector: 'app-chatbot',
  standalone: true,
  imports: [CommonModule, FormsModule],
  templateUrl: './chatbot.component.html',
  styleUrls: ['./chatbot.component.css']
})
export class ChatbotComponent implements OnInit, AfterViewChecked {
  @ViewChild('scrollMe') private myScrollContainer!: ElementRef;

  problems: ProblemSolution[] = [];
  messages: Message[] = [];
  userInput: string = '';
  isLoading: boolean = false;

  constructor(private apiService: ApiService) { }

  ngOnInit(): void {
    this.loadProblems();
    this.messages.push({text: 'Bonjour ! Comment puis-je vous aider ?', isUser: false});
  }

  ngAfterViewChecked() {
    this.scrollToBottom();
  }

  loadProblems(): void {
    this.apiService.getProblems().subscribe(data => {
      this.problems = data;
    });
  }

  selectProblem(problemText: string): void {
    this.userInput = problemText;
  }

  sendMessage(event: Event): void {
    event.preventDefault();
    if (!this.userInput.trim() || this.isLoading) return;

    const userQuery = this.userInput;
    this.messages.push({ text: userQuery, isUser: true });
    this.isLoading = true;
    this.userInput = '';

    // --- MODIFICATION ICI ---
    // Préparer l'historique pour l'envoyer au backend
    // On prend tous les messages sauf le dernier (qui est la question actuelle)
    const historyToBeSent = this.messages
      .slice(0, -1) 
      .map(msg => (msg.isUser ? 'Utilisateur: ' : 'Assistant: ') + msg.text);

    this.apiService.sendMessage(userQuery, historyToBeSent).subscribe({
      next: (response) => {
        this.messages.push({ text: response.answer, isUser: false });
        this.isLoading = false;
      },
      error: (err) => {
        this.messages.push({ text: 'Désolé, une erreur est survenue.', isUser: false });
        this.isLoading = false;
      }
    });
  }

  private scrollToBottom(): void {
    try {
      this.myScrollContainer.nativeElement.scrollTop = this.myScrollContainer.nativeElement.scrollHeight;
    } catch (err) { }
  }
}
