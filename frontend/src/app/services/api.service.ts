import { Injectable } from '@angular/core';
import { HttpClient } from '@angular/common/http';
import { Observable } from 'rxjs';

export interface ProblemSolution {
  id?: number;
  Probleme: string;
  Solution: string;
}

@Injectable({
  providedIn: 'root'
})
export class ApiService {
  private apiUrl = 'http://127.0.0.1:5000/api'; // URL de votre backend Flask

  constructor(private http: HttpClient) { }

  getProblems(): Observable<ProblemSolution[]> {
    return this.http.get<ProblemSolution[]>(`${this.apiUrl}/problems`);
  }

  sendMessage(query: string, history: string[]): Observable<{ answer: string }> {
      return this.http.post<{ answer: string }>(`${this.apiUrl}/chat`, { query, history });
    }


  addProblem(problem: ProblemSolution): Observable<ProblemSolution> {
    return this.http.post<ProblemSolution>(`${this.apiUrl}/problems`, problem);
  }

  updateProblem(id: number, problem: ProblemSolution): Observable<ProblemSolution> {
    return this.http.put<ProblemSolution>(`${this.apiUrl}/problems/${id}`, problem);
  }

  deleteProblem(id: number): Observable<any> {
    return this.http.delete(`${this.apiUrl}/problems/${id}`);
  }
}
